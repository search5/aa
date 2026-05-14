# Phase 3 — 인증 (Authentication)

## 목표
세션 기반 자체 인증 시스템을 구현한다.
bcrypt 비밀번호 해시, CSRF 보호, 비밀번호 만료·재사용 방지까지 포함한다.

---

## 생성할 파일 목록

```
src/avantfax/auth/
├── __init__.py          # Blueprint 정의
├── routes.py            # /auth/login, /auth/logout, /auth/forgot, /auth/change-password
├── forms.py             # LoginForm, ChangePasswordForm, ForgotPasswordForm
├── decorators.py        # @login_required, @admin_required
└── utils.py             # 세션 헬퍼, 토큰 생성

tests/unit/
├── test_auth_utils.py
├── test_auth_decorators.py
├── test_auth_routes.py
└── test_auth_forms.py
```

---

## 구현 상세

### `src/avantfax/auth/__init__.py`
```python
from flask import Blueprint

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")

from . import routes  # noqa: E402, F401
```

### `src/avantfax/auth/utils.py`
```python
import secrets
from datetime import datetime, timezone
from flask import session, current_app
from avantfax.models.user import User

SESSION_KEY = "user_id"
LOGIN_AT_KEY = "logged_in_at"

def login_user(user: User, ip: str) -> None:
    session.clear()
    session[SESSION_KEY] = user.id
    session[LOGIN_AT_KEY] = datetime.now(timezone.utc).timestamp()
    user.last_login = datetime.now(timezone.utc)
    user.last_ip = ip

def logout_user() -> None:
    session.clear()

def get_current_user() -> User | None:
    user_id = session.get(SESSION_KEY)
    if not user_id:
        return None
    return User.query.get(user_id)

def is_session_valid() -> bool:
    """세션 만료 여부 확인 (SESSION_LIFETIME_HOURS 기준)"""
    logged_in_at = session.get(LOGIN_AT_KEY)
    if not logged_in_at:
        return False
    lifetime = current_app.config["SESSION_LIFETIME_HOURS"] * 3600
    elapsed = datetime.now(timezone.utc).timestamp() - logged_in_at
    return elapsed < lifetime

def generate_reset_token() -> str:
    return secrets.token_urlsafe(32)
```

### `src/avantfax/auth/decorators.py`
```python
from functools import wraps
from flask import redirect, url_for, abort
from .utils import get_current_user, is_session_valid

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        user = get_current_user()
        if not user or not is_session_valid():
            return redirect(url_for("auth.login"))
        if user.is_password_expired():
            return redirect(url_for("auth.change_password"))
        return f(*args, **kwargs)
    return decorated

def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        user = get_current_user()
        if not user or not user.is_admin:
            abort(403)
        return f(*args, **kwargs)
    return decorated
```

### `src/avantfax/auth/forms.py`
```python
from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, BooleanField
from wtforms.validators import DataRequired, Email, Length, EqualTo

class LoginForm(FlaskForm):
    username = StringField("Username", validators=[DataRequired(), Length(max=40)])
    password = PasswordField("Password", validators=[DataRequired()])
    remember = BooleanField("Remember me")

class ChangePasswordForm(FlaskForm):
    current_password = PasswordField("Current Password", validators=[DataRequired()])
    new_password = PasswordField("New Password", validators=[DataRequired(), Length(min=8)])
    confirm_password = PasswordField(
        "Confirm Password",
        validators=[DataRequired(), EqualTo("new_password")]
    )

class ForgotPasswordForm(FlaskForm):
    email = StringField("Email", validators=[DataRequired(), Email()])
```

### `src/avantfax/auth/routes.py`
```python
from flask import render_template, redirect, url_for, request, flash, current_app
from avantfax.extensions import db
from avantfax.models.user import User, UserPassword
from .forms import LoginForm, ChangePasswordForm, ForgotPasswordForm
from .utils import login_user, logout_user, get_current_user
from .decorators import login_required
from . import auth_bp

MAX_ATTEMPTS_KEY = "login_attempts"

@auth_bp.get("/login")
@auth_bp.post("/login")
def login():
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(
            username=form.username.data, deleted=False, acc_enabled=True
        ).first()

        if user and user.check_password(form.password.data):
            login_user(user, request.remote_addr or "")
            db.session.commit()
            return redirect(url_for("inbox.index"))

        flash("Invalid username or password.", "error")

    return render_template("auth/login.html", form=form)

@auth_bp.post("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("auth.login"))

@auth_bp.get("/change-password")
@auth_bp.post("/change-password")
@login_required
def change_password():
    user = get_current_user()
    form = ChangePasswordForm()

    if form.validate_on_submit():
        if not user.check_password(form.current_password.data):
            flash("Current password is incorrect.", "error")
            return render_template("auth/change_password.html", form=form)

        new_hash = _hash_password(form.new_password.data)

        # 재사용 방지 검사
        if user.pwd_reuse:
            for past in user.past_passwords:
                import bcrypt
                if bcrypt.checkpw(form.new_password.data.encode(), past.pwd_hash.encode()):
                    flash("Cannot reuse a previous password.", "error")
                    return render_template("auth/change_password.html", form=form)

        # 현재 해시를 과거 목록에 저장
        db.session.add(UserPassword(user_id=user.id, pwd_hash=user.password_hash))
        user.password_hash = new_hash
        user.was_reset = False
        _update_expiry(user)
        db.session.commit()
        flash("Password changed successfully.", "success")
        return redirect(url_for("inbox.index"))

    return render_template("auth/change_password.html", form=form)

@auth_bp.get("/forgot")
@auth_bp.post("/forgot")
def forgot():
    form = ForgotPasswordForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data, deleted=False).first()
        if user:
            _send_reset_email(user)
        flash("If that email is registered, you will receive a reset link.", "info")
        return redirect(url_for("auth.login"))
    return render_template("auth/forgot.html", form=form)

def _hash_password(plain: str) -> str:
    import bcrypt
    work_factor = current_app.config.get("BCRYPT_WORK_FACTOR", 12)
    return bcrypt.hashpw(plain.encode(), bcrypt.gensalt(rounds=work_factor)).decode()

def _update_expiry(user: User) -> None:
    from datetime import date, timedelta
    if user.pwd_cycle:
        user.pwd_expire = date.today() + timedelta(days=user.pwd_cycle)

def _send_reset_email(user: User) -> None:
    from avantfax.mail.mailer import send_password_reset
    from .utils import generate_reset_token
    token = generate_reset_token()
    # TODO: token을 DB에 저장 후 링크 발송
    send_password_reset(user.email, token)
```

---

## 테스트 (TDD — 먼저 작성)

### `tests/unit/test_auth_utils.py`
```python
from avantfax.auth.utils import login_user, logout_user, get_current_user, is_session_valid

class TestLoginUser:
    def test_login_sets_session(self, app, sample_user):
        with app.test_request_context():
            from flask import session
            login_user(sample_user, "127.0.0.1")
            assert session["user_id"] == sample_user.id
            assert "logged_in_at" in session

    def test_logout_clears_session(self, app, sample_user):
        with app.test_request_context():
            from flask import session
            login_user(sample_user, "127.0.0.1")
            logout_user()
            assert "user_id" not in session

class TestSessionValid:
    def test_valid_session(self, app, sample_user):
        with app.test_request_context():
            from flask import session
            login_user(sample_user, "127.0.0.1")
            assert is_session_valid() is True

    def test_empty_session_invalid(self, app):
        with app.test_request_context():
            assert is_session_valid() is False

    def test_expired_session_invalid(self, app, sample_user):
        with app.test_request_context():
            from flask import session
            import time
            login_user(sample_user, "127.0.0.1")
            session["logged_in_at"] = time.time() - (9 * 3600)  # 9시간 전
            assert is_session_valid() is False
```

### `tests/unit/test_auth_routes.py`
```python
class TestLoginRoute:
    def test_get_login_page(self, client):
        resp = client.get("/auth/login")
        assert resp.status_code == 200
        assert b"login" in resp.data.lower()

    def test_login_success_redirects(self, client, sample_user):
        resp = client.post("/auth/login", data={
            "username": "testuser",
            "password": "testpass123",
        }, follow_redirects=False)
        assert resp.status_code == 302
        assert "/inbox" in resp.headers["Location"]

    def test_login_wrong_password(self, client, sample_user):
        resp = client.post("/auth/login", data={
            "username": "testuser",
            "password": "wrongpass",
        })
        assert resp.status_code == 200
        assert b"Invalid" in resp.data

    def test_login_nonexistent_user(self, client):
        resp = client.post("/auth/login", data={
            "username": "nobody",
            "password": "anything",
        })
        assert resp.status_code == 200
        assert b"Invalid" in resp.data

    def test_login_disabled_account(self, client, disabled_user):
        resp = client.post("/auth/login", data={
            "username": disabled_user.username,
            "password": "testpass123",
        })
        assert b"Invalid" in resp.data

class TestLogoutRoute:
    def test_logout_clears_session(self, auth_client):
        resp = auth_client.post("/auth/logout", follow_redirects=False)
        assert resp.status_code == 302
        # 로그아웃 후 보호된 페이지 접근 시 리다이렉트
        resp2 = auth_client.get("/inbox/")
        assert resp2.status_code == 302

class TestChangePasswordRoute:
    def test_change_password_success(self, auth_client, sample_user, db_session):
        resp = auth_client.post("/auth/change-password", data={
            "current_password": "testpass123",
            "new_password": "newpass456!",
            "confirm_password": "newpass456!",
        }, follow_redirects=False)
        assert resp.status_code == 302
        db_session.refresh(sample_user)
        assert sample_user.check_password("newpass456!")

    def test_change_password_wrong_current(self, auth_client):
        resp = auth_client.post("/auth/change-password", data={
            "current_password": "wrongcurrent",
            "new_password": "newpass456!",
            "confirm_password": "newpass456!",
        })
        assert b"incorrect" in resp.data.lower()

    def test_change_password_mismatch(self, auth_client):
        resp = auth_client.post("/auth/change-password", data={
            "current_password": "testpass123",
            "new_password": "newpass456!",
            "confirm_password": "different!",
        })
        assert resp.status_code == 200

class TestLoginRequired:
    def test_protected_route_redirects_when_not_logged_in(self, client):
        resp = client.get("/inbox/")
        assert resp.status_code == 302
        assert "/auth/login" in resp.headers["Location"]

class TestAdminRequired:
    def test_admin_route_blocked_for_normal_user(self, auth_client):
        resp = auth_client.get("/admin/users")
        assert resp.status_code == 403

    def test_admin_route_allowed_for_admin(self, admin_client):
        resp = admin_client.get("/admin/users")
        assert resp.status_code == 200
```

### `tests/conftest.py` 추가 fixture
```python
@pytest.fixture
def auth_client(client, sample_user):
    client.post("/auth/login", data={
        "username": "testuser",
        "password": "testpass123",
    })
    return client

@pytest.fixture
def admin_user(db_session):
    from avantfax.models.user import User
    user = User(username="adminuser", email="admin@example.com", is_admin=True)
    user.set_password("adminpass123")
    db_session.add(user)
    db_session.commit()
    return user

@pytest.fixture
def admin_client(client, admin_user):
    client.post("/auth/login", data={
        "username": "adminuser",
        "password": "adminpass123",
    })
    return client

@pytest.fixture
def disabled_user(db_session):
    from avantfax.models.user import User
    user = User(username="disabled", email="disabled@example.com", acc_enabled=False)
    user.set_password("testpass123")
    db_session.add(user)
    db_session.commit()
    return user
```

---

## 보안 고려 사항

| 항목 | 구현 |
|------|------|
| 비밀번호 해시 | bcrypt (work factor 12) |
| CSRF | Flask-WTF `CSRFProtect`, 모든 POST에 토큰 필수 |
| 세션 만료 | `SESSION_LIFETIME_HOURS` (기본 8시간) |
| 비밀번호 최소 길이 | 8자 (WTForms `Length(min=8)`) |
| 비밀번호 재사용 방지 | `UserPassword` 테이블 조회 |
| 비밀번호 만료 | `pwd_expire` 초과 시 `/change-password` 강제 리다이렉트 |
| 타이밍 공격 방지 | `bcrypt.checkpw` 사용 (상수 시간 비교) |
| 계정 비활성화 | `acc_enabled=False` 계정 로그인 차단 |
| Soft delete | `deleted=True` 계정 로그인 차단 |

---

## 완료 기준
- [ ] 로그인/로그아웃 동작 확인
- [ ] 잘못된 비밀번호 거부 확인
- [ ] 비밀번호 만료 → 변경 페이지 강제 리다이렉트
- [ ] 비밀번호 재사용 방지 동작
- [ ] CSRF 없는 POST 요청 거부 (운영 모드)
- [ ] `@login_required` / `@admin_required` 정상 동작
- [ ] 모든 테스트 통과 + 커버리지 90% 이상

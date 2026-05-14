# Phase 8 — 관리자 패널 (Admin Panel)

## 목표
관리자 전용 기능 전체를 구현한다.
사용자 관리, 모뎀 설정, DID/바코드 라우팅, Fax-to-Email, 카테고리, 커버 페이지, 동적 설정, 시스템 로그.

---

## 생성할 파일 목록

```
src/avantfax/
├── admin/
│   ├── __init__.py
│   ├── routes.py
│   └── forms.py
└── templates/
    └── admin/
        ├── index.html
        ├── users.html
        ├── users_edit.html
        ├── modems.html
        ├── modems_edit.html
        ├── did_routes.html
        ├── did_routes_edit.html
        ├── barcode_routes.html
        ├── barcode_routes_edit.html
        ├── categories.html
        ├── categories_edit.html
        ├── covers.html
        ├── covers_edit.html
        ├── dynconf.html
        └── syslog.html

tests/unit/
└── test_admin_routes.py
```

---

## URL 구조

| Method | URL | 설명 |
|--------|-----|------|
| GET | `/admin/` | 관리자 대시보드 |
| **사용자** | | |
| GET | `/admin/users` | 사용자 목록 |
| GET/POST | `/admin/users/new` | 사용자 추가 |
| GET/POST | `/admin/users/<id>/edit` | 사용자 수정 |
| POST | `/admin/users/<id>/delete` | 사용자 삭제 |
| POST | `/admin/users/<id>/toggle` | 활성/비활성 토글 |
| **모뎀** | | |
| GET | `/admin/modems` | 모뎀 목록 |
| GET/POST | `/admin/modems/new` | 모뎀 추가 |
| GET/POST | `/admin/modems/<id>/edit` | 모뎀 수정 |
| POST | `/admin/modems/<id>/delete` | 모뎀 삭제 |
| **DID 라우팅** | | |
| GET | `/admin/did-routes` | 목록 |
| GET/POST | `/admin/did-routes/new` | 추가 |
| GET/POST | `/admin/did-routes/<id>/edit` | 수정 |
| POST | `/admin/did-routes/<id>/delete` | 삭제 |
| **바코드 라우팅** | | |
| GET | `/admin/barcode-routes` | 목록 |
| GET/POST | `/admin/barcode-routes/new` | 추가 |
| GET/POST | `/admin/barcode-routes/<id>/edit` | 수정 |
| POST | `/admin/barcode-routes/<id>/delete` | 삭제 |
| **카테고리** | | |
| GET | `/admin/categories` | 목록 |
| GET/POST | `/admin/categories/new` | 추가 |
| POST | `/admin/categories/<id>/delete` | 삭제 |
| **커버 페이지** | | |
| GET | `/admin/covers` | 목록 |
| GET/POST | `/admin/covers/new` | 추가 |
| POST | `/admin/covers/<id>/delete` | 삭제 |
| **동적 설정** | | |
| GET | `/admin/dynconf` | 블랙리스트 목록 |
| POST | `/admin/dynconf/new` | 항목 추가 |
| POST | `/admin/dynconf/<id>/delete` | 삭제 |
| **시스템 로그** | | |
| GET | `/admin/syslog` | 로그 목록 (페이지네이션) |

---

## 구현 상세

### `src/avantfax/admin/forms.py`
```python
from flask_wtf import FlaskForm
from wtforms import (StringField, PasswordField, BooleanField,
                     SelectField, SelectMultipleField, DateField, IntegerField)
from wtforms.validators import DataRequired, Email, Optional, Length, NumberRange

class UserCreateForm(FlaskForm):
    username = StringField("Username", validators=[DataRequired(), Length(max=40)])
    name = StringField("Full Name", validators=[Optional(), Length(max=40)])
    email = StringField("Email", validators=[DataRequired(), Email(), Length(max=99)])
    password = PasswordField("Password", validators=[DataRequired(), Length(min=8)])
    is_admin = BooleanField("Admin")
    is_superuser = BooleanField("Superuser")
    can_delete = BooleanField("Can Delete Faxes")
    any_modem = BooleanField("Access All Modems")
    acc_enabled = BooleanField("Account Enabled", default=True)
    language = SelectField("Language", choices=[
        ("en", "English"), ("ko", "Korean"), ("ja", "Japanese"),
        ("de", "German"), ("fr", "French"), ("es", "Spanish"),
    ])
    pwd_cycle = IntegerField("Password Cycle (days)", validators=[Optional(), NumberRange(min=0)])
    pwd_reuse = BooleanField("Prevent Password Reuse")

class UserEditForm(UserCreateForm):
    password = PasswordField("New Password (leave blank to keep)", validators=[Optional(), Length(min=8)])

class ModemForm(FlaskForm):
    device = StringField("Device", validators=[DataRequired(), Length(max=10)])
    alias = StringField("Alias", validators=[Optional(), Length(max=40)])
    contact = StringField("Notification Email", validators=[Optional(), Email(), Length(max=100)])
    printer = StringField("Printer", validators=[Optional(), Length(max=100)])
    category_id = SelectField("Category", coerce=int, choices=[(0, "— None —")])

class DIDRouteForm(FlaskForm):
    route_code = StringField("DID Code", validators=[DataRequired(), Length(max=10)])
    alias = StringField("Alias", validators=[Optional(), Length(max=40)])
    contact = StringField("Notification Email", validators=[Optional(), Email(), Length(max=100)])
    printer = StringField("Printer", validators=[Optional(), Length(max=100)])
    category_id = SelectField("Category", coerce=int, choices=[(0, "— None —")])

class BarcodeRouteForm(FlaskForm):
    barcode = StringField("Barcode Pattern", validators=[DataRequired()])
    alias = StringField("Alias", validators=[Optional(), Length(max=40)])
    contact = StringField("Notification Email", validators=[Optional(), Email(), Length(max=100)])
    printer = StringField("Printer", validators=[Optional(), Length(max=100)])
    category_id = SelectField("Category", coerce=int, choices=[(0, "— None —")])

class FaxCategoryForm(FlaskForm):
    name = StringField("Category Name", validators=[DataRequired(), Length(max=30)])

class CoverPageForm(FlaskForm):
    title = StringField("Title", validators=[DataRequired(), Length(max=64)])
    file = StringField("Filename", validators=[DataRequired(), Length(max=255)])

class DynConfForm(FlaskForm):
    device = StringField("Device", validators=[Optional(), Length(max=20)])
    call_id = StringField("Caller ID", validators=[Optional(), Length(max=100)])
```

### `src/avantfax/admin/routes.py` (핵심 부분)
```python
from flask import render_template, redirect, url_for, request, flash, abort
from avantfax.extensions import db
from avantfax.models.user import User, UserPassword
from avantfax.models.modem import Modem
from avantfax.models.routing import DIDRoute, BarcodeRoute
from avantfax.models.category import FaxCategory
from avantfax.models.cover import CoverPage
from avantfax.models.dynconf import DynConf
from avantfax.models.syslog import SysLog
from avantfax.auth.decorators import login_required, admin_required
from .forms import (UserCreateForm, UserEditForm, ModemForm, DIDRouteForm,
                    BarcodeRouteForm, FaxCategoryForm, CoverPageForm, DynConfForm)
from . import admin_bp

@admin_bp.get("/")
@login_required
@admin_required
def index():
    stats = {
        "users": db.session.scalar(db.select(db.func.count(User.id))),
        "modems": db.session.scalar(db.select(db.func.count(Modem.id))),
    }
    return render_template("admin/index.html", stats=stats)

# ── 사용자 관리 ───────────────────────────────────────────────

@admin_bp.get("/users")
@login_required
@admin_required
def users():
    users = db.session.scalars(
        db.select(User).where(User.deleted == False).order_by(User.username)
    ).all()
    return render_template("admin/users.html", users=users)

@admin_bp.get("/users/new")
@admin_bp.post("/users/new")
@login_required
@admin_required
def user_create():
    form = UserCreateForm()
    if form.validate_on_submit():
        if db.session.scalars(db.select(User).where(User.username == form.username.data)).first():
            flash("Username already exists.", "error")
            return render_template("admin/users_edit.html", form=form)
        user = User(
            username=form.username.data,
            name=form.name.data,
            email=form.email.data,
            is_admin=form.is_admin.data,
            is_superuser=form.is_superuser.data,
            can_delete=form.can_delete.data,
            any_modem=form.any_modem.data,
            acc_enabled=form.acc_enabled.data,
            language=form.language.data,
            pwd_cycle=form.pwd_cycle.data or 0,
            pwd_reuse=form.pwd_reuse.data,
            was_reset=True,
        )
        user.set_password(form.password.data)
        db.session.add(user)
        db.session.add(UserPassword(user=user, pwd_hash=user.password_hash))
        db.session.commit()
        _log(f"Created user {user.username}")
        flash(f"User {user.username} created.", "success")
        return redirect(url_for("admin.users"))
    return render_template("admin/users_edit.html", form=form)

@admin_bp.get("/users/<int:user_id>/edit")
@admin_bp.post("/users/<int:user_id>/edit")
@login_required
@admin_required
def user_edit(user_id: int):
    user = db.get_or_404(User, user_id)
    form = UserEditForm(obj=user)
    if form.validate_on_submit():
        form.populate_obj(user)
        if form.password.data:
            user.set_password(form.password.data)
        db.session.commit()
        _log(f"Edited user {user.username}")
        flash("User updated.", "success")
        return redirect(url_for("admin.users"))
    return render_template("admin/users_edit.html", form=form, user=user)

@admin_bp.post("/users/<int:user_id>/delete")
@login_required
@admin_required
def user_delete(user_id: int):
    user = db.get_or_404(User, user_id)
    user.deleted = True
    user.acc_enabled = False
    import time
    user.username = f"{user.username}_{int(time.time())}"  # 재사용 방지
    db.session.commit()
    _log(f"Deleted user id={user_id}")
    flash("User deleted.", "success")
    return redirect(url_for("admin.users"))

@admin_bp.post("/users/<int:user_id>/toggle")
@login_required
@admin_required
def user_toggle(user_id: int):
    user = db.get_or_404(User, user_id)
    user.acc_enabled = not user.acc_enabled
    db.session.commit()
    return redirect(url_for("admin.users"))

# ── 시스템 로그 ───────────────────────────────────────────────

@admin_bp.get("/syslog")
@login_required
@admin_required
def syslog():
    page = request.args.get("page", 1, type=int)
    pagination = db.paginate(
        db.select(SysLog).order_by(SysLog.log_date.desc()),
        page=page, per_page=50
    )
    return render_template("admin/syslog.html", pagination=pagination)

def _log(text: str) -> None:
    from datetime import datetime, timezone
    db.session.add(SysLog(log_text=text, log_date=datetime.now(timezone.utc)))
    db.session.commit()
```

---

## 테스트 (TDD — 먼저 작성)

### `tests/unit/test_admin_routes.py`
```python
class TestAdminAccess:
    def test_admin_index_requires_login(self, client):
        assert client.get("/admin/").status_code == 302

    def test_admin_index_requires_admin(self, auth_client):
        # 일반 사용자는 403
        assert auth_client.get("/admin/").status_code == 403

    def test_admin_index_allowed_for_admin(self, admin_client):
        assert admin_client.get("/admin/").status_code == 200

class TestUserManagement:
    def test_user_list(self, admin_client, sample_user):
        resp = admin_client.get("/admin/users")
        assert resp.status_code == 200
        assert sample_user.username.encode() in resp.data

    def test_create_user(self, admin_client, db_session):
        resp = admin_client.post("/admin/users/new", data={
            "username": "newuser",
            "name": "New User",
            "email": "new@example.com",
            "password": "securepass123",
            "language": "en",
        }, follow_redirects=False)
        assert resp.status_code == 302
        from avantfax.models.user import User
        from avantfax.extensions import db
        user = db_session.scalars(db.select(User).where(User.username == "newuser")).first()
        assert user is not None
        assert user.was_reset is True

    def test_create_user_duplicate_username(self, admin_client, sample_user):
        resp = admin_client.post("/admin/users/new", data={
            "username": "testuser",
            "email": "other@example.com",
            "password": "securepass123",
            "language": "en",
        })
        assert resp.status_code == 200
        assert b"already exists" in resp.data.lower()

    def test_delete_user_soft_deletes(self, admin_client, db_session):
        from avantfax.models.user import User
        from avantfax.extensions import db
        target = User(username="victim", email="v@example.com")
        target.set_password("pass")
        db_session.add(target); db_session.commit()
        target_id = target.id
        admin_client.post(f"/admin/users/{target_id}/delete")
        db_session.refresh(target)
        assert target.deleted is True
        assert target.acc_enabled is False

    def test_toggle_user_enabled(self, admin_client, db_session, sample_user):
        original = sample_user.acc_enabled
        admin_client.post(f"/admin/users/{sample_user.id}/toggle")
        db_session.refresh(sample_user)
        assert sample_user.acc_enabled is not original

class TestModemManagement:
    def test_modem_list(self, admin_client):
        assert admin_client.get("/admin/modems").status_code == 200

    def test_create_modem(self, admin_client, db_session):
        resp = admin_client.post("/admin/modems/new", data={
            "device": "tty0",
            "alias": "Primary",
            "category_id": 0,
        }, follow_redirects=False)
        assert resp.status_code == 302
        from avantfax.models.modem import Modem
        from avantfax.extensions import db
        modem = db_session.scalars(db.select(Modem).where(Modem.device == "tty0")).first()
        assert modem is not None

class TestDIDRouteManagement:
    def test_did_route_list(self, admin_client):
        assert admin_client.get("/admin/did-routes").status_code == 200

    def test_create_did_route(self, admin_client, db_session):
        resp = admin_client.post("/admin/did-routes/new", data={
            "route_code": "0501",
            "alias": "Sales",
            "category_id": 0,
        }, follow_redirects=False)
        assert resp.status_code == 302

class TestSyslog:
    def test_syslog_list(self, admin_client, db_session):
        from avantfax.models.syslog import SysLog
        from datetime import datetime, timezone
        log = SysLog(log_text="Test log entry", log_date=datetime.now(timezone.utc))
        db_session.add(log); db_session.commit()
        resp = admin_client.get("/admin/syslog")
        assert resp.status_code == 200
        assert b"Test log entry" in resp.data

class TestDynConf:
    def test_create_blacklist_entry(self, admin_client, db_session):
        resp = admin_client.post("/admin/dynconf/new", data={
            "device": "tty0",
            "call_id": "+821012345678",
        }, follow_redirects=False)
        assert resp.status_code == 302
        from avantfax.models.dynconf import DynConf
        from avantfax.extensions import db
        entry = db_session.scalars(
            db.select(DynConf).where(DynConf.call_id == "+821012345678")
        ).first()
        assert entry is not None
```

---

## 완료 기준
- [ ] 비관리자 접근 시 403 응답
- [ ] 사용자 CRUD (soft delete, 타임스탬프 append, 활성 토글)
- [ ] 모뎀 CRUD
- [ ] DID/바코드 라우팅 CRUD
- [ ] 카테고리/커버 페이지 CRUD
- [ ] 동적 설정 (블랙리스트) CRUD
- [ ] 시스템 로그 조회 (페이지네이션)
- [ ] 모든 관리 작업에 SysLog 기록
- [ ] 모든 테스트 통과 + 커버리지 90% 이상

# Phase 4 — 인박스 / 아웃박스 / 아카이브

## 목표
수신된 팩스 목록 조회, 할당, 노트, 삭제, 아카이브 이동을 구현한다.
발신 팩스(아웃박스)와 아카이브 뷰도 포함한다.

---

## 생성할 파일 목록

```
src/avantfax/
├── inbox/
│   ├── __init__.py
│   └── routes.py
├── outbox/
│   ├── __init__.py
│   └── routes.py
├── archive/
│   ├── __init__.py
│   └── routes.py
└── templates/
    ├── inbox/
    │   └── index.html
    ├── outbox/
    │   └── index.html
    └── archive/
        └── index.html

tests/unit/
├── test_inbox_routes.py
├── test_outbox_routes.py
└── test_archive_routes.py
```

---

## URL 구조

| Method | URL | 설명 |
|--------|-----|------|
| GET | `/inbox/` | 수신 팩스 목록 |
| POST | `/inbox/<id>/assign` | 팩스 할당 (사용자 지정) |
| POST | `/inbox/<id>/note` | 팩스 노트 설정 |
| POST | `/inbox/<id>/archive` | 아카이브로 이동 |
| POST | `/inbox/<id>/delete` | 삭제 |
| GET | `/outbox/` | 발신 팩스 목록 |
| POST | `/outbox/<id>/archive` | 아카이브로 이동 |
| POST | `/outbox/<id>/delete` | 삭제 |
| GET | `/archive/` | 아카이브 목록 (수신/발신) |
| GET | `/archive/in` | 수신 아카이브 |
| GET | `/archive/out` | 발신 아카이브 |
| POST | `/archive/<id>/delete` | 아카이브에서 삭제 |
| POST | `/archive/<id>/restore` | 아카이브에서 복원 |

---

## 구현 상세

### `src/avantfax/inbox/routes.py`
```python
from flask import render_template, redirect, url_for, request, abort
from avantfax.extensions import db
from avantfax.models.fax import Fax
from avantfax.models.user import User
from avantfax.auth.decorators import login_required
from avantfax.auth.utils import get_current_user
from . import inbox_bp

@inbox_bp.get("/")
@login_required
def index():
    current_user = get_current_user()
    page = request.args.get("page", 1, type=int)
    per_page = current_user.fax_per_page_inbox or 10

    query = (
        db.select(Fax)
        .where(Fax.is_inbox == True, Fax.is_archived == False)
        .order_by(Fax.last_operation.desc())
    )

    # 일반 사용자는 자신에게 할당된 팩스만 조회
    if not current_user.is_superuser and not current_user.any_modem:
        query = query.where(Fax.user_id == current_user.id)

    pagination = db.paginate(query, page=page, per_page=per_page)
    return render_template("inbox/index.html", pagination=pagination)

@inbox_bp.post("/<int:fax_id>/assign")
@login_required
def assign(fax_id: int):
    fax = db.get_or_404(Fax, fax_id)
    _assert_inbox(fax)
    user_id = request.form.get("user_id", type=int)
    if user_id:
        fax.user_id = user_id
        db.session.commit()
    return redirect(url_for("inbox.index"))

@inbox_bp.post("/<int:fax_id>/note")
@login_required
def set_note(fax_id: int):
    fax = db.get_or_404(Fax, fax_id)
    _assert_inbox(fax)
    fax.description = request.form.get("note", "")
    db.session.commit()
    return redirect(url_for("inbox.index"))

@inbox_bp.post("/<int:fax_id>/archive")
@login_required
def archive(fax_id: int):
    fax = db.get_or_404(Fax, fax_id)
    _assert_inbox(fax)
    from datetime import datetime, timezone
    fax.is_archived = True
    fax.arch_stamp = datetime.now(timezone.utc)
    db.session.commit()
    return redirect(url_for("inbox.index"))

@inbox_bp.post("/<int:fax_id>/delete")
@login_required
def delete(fax_id: int):
    fax = db.get_or_404(Fax, fax_id)
    _assert_can_delete(fax)
    db.session.delete(fax)
    db.session.commit()
    return redirect(url_for("inbox.index"))

def _assert_inbox(fax: Fax) -> None:
    if not fax.is_inbox:
        abort(400)

def _assert_can_delete(fax: Fax) -> None:
    user = get_current_user()
    if not (user.can_delete or user.is_admin or user.is_superuser):
        abort(403)
```

### `src/avantfax/archive/routes.py`
```python
@archive_bp.get("/")
@login_required
def index():
    return redirect(url_for("archive.inbox_archive"))

@archive_bp.get("/in")
@login_required
def inbox_archive():
    page = request.args.get("page", 1, type=int)
    per_page = get_current_user().fax_per_page_archive or 10
    query = (
        db.select(Fax)
        .where(Fax.is_inbox == True, Fax.is_archived == True)
        .order_by(Fax.arch_stamp.desc())
    )
    pagination = db.paginate(query, page=page, per_page=per_page)
    return render_template("archive/index.html", pagination=pagination, mode="in")

@archive_bp.get("/out")
@login_required
def outbox_archive():
    page = request.args.get("page", 1, type=int)
    per_page = get_current_user().fax_per_page_archive or 10
    query = (
        db.select(Fax)
        .where(Fax.is_inbox == False, Fax.is_archived == True)
        .order_by(Fax.arch_stamp.desc())
    )
    pagination = db.paginate(query, page=page, per_page=per_page)
    return render_template("archive/index.html", pagination=pagination, mode="out")

@archive_bp.post("/<int:fax_id>/restore")
@login_required
def restore(fax_id: int):
    fax = db.get_or_404(Fax, fax_id)
    fax.is_archived = False
    fax.arch_stamp = None
    db.session.commit()
    return redirect(url_for("archive.inbox_archive" if fax.is_inbox else "archive.outbox_archive"))

@archive_bp.post("/<int:fax_id>/delete")
@login_required
def delete(fax_id: int):
    fax = db.get_or_404(Fax, fax_id)
    _assert_can_delete(fax)
    db.session.delete(fax)
    db.session.commit()
    return redirect(url_for("archive.index"))
```

---

## 테스트 (TDD — 먼저 작성)

### `tests/unit/test_inbox_routes.py`
```python
import pytest

class TestInboxIndex:
    def test_redirects_when_not_logged_in(self, client):
        resp = client.get("/inbox/")
        assert resp.status_code == 302
        assert "/auth/login" in resp.headers["Location"]

    def test_returns_200_when_logged_in(self, auth_client):
        resp = auth_client.get("/inbox/")
        assert resp.status_code == 200

    def test_shows_inbox_faxes(self, auth_client, db_session, sample_user, inbox_fax):
        resp = auth_client.get("/inbox/")
        assert resp.status_code == 200
        assert inbox_fax.orig_fax_num.encode() in resp.data

    def test_does_not_show_archived_faxes(self, auth_client, db_session, archived_fax):
        resp = auth_client.get("/inbox/")
        assert archived_fax.orig_fax_num.encode() not in resp.data

class TestInboxAssign:
    def test_assign_fax_to_user(self, auth_client, db_session, inbox_fax, sample_user):
        other = _make_user(db_session, "other", "other@example.com")
        resp = auth_client.post(f"/inbox/{inbox_fax.id}/assign",
                                data={"user_id": other.id},
                                follow_redirects=False)
        assert resp.status_code == 302
        db_session.refresh(inbox_fax)
        assert inbox_fax.user_id == other.id

    def test_assign_nonexistent_fax_returns_404(self, auth_client):
        resp = auth_client.post("/inbox/99999/assign", data={"user_id": 1})
        assert resp.status_code == 404

class TestInboxNote:
    def test_set_note(self, auth_client, db_session, inbox_fax):
        resp = auth_client.post(f"/inbox/{inbox_fax.id}/note",
                                data={"note": "Important doc"},
                                follow_redirects=False)
        assert resp.status_code == 302
        db_session.refresh(inbox_fax)
        assert inbox_fax.description == "Important doc"

class TestInboxArchive:
    def test_archive_fax(self, auth_client, db_session, inbox_fax):
        resp = auth_client.post(f"/inbox/{inbox_fax.id}/archive",
                                follow_redirects=False)
        assert resp.status_code == 302
        db_session.refresh(inbox_fax)
        assert inbox_fax.is_archived is True
        assert inbox_fax.arch_stamp is not None

class TestInboxDelete:
    def test_delete_fax_by_admin(self, admin_client, db_session, inbox_fax):
        fax_id = inbox_fax.id
        admin_client.post(f"/inbox/{fax_id}/delete")
        assert db_session.get(type(inbox_fax), fax_id) is None

    def test_delete_blocked_for_normal_user_without_permission(self, auth_client, inbox_fax):
        resp = auth_client.post(f"/inbox/{inbox_fax.id}/delete")
        assert resp.status_code == 403

class TestArchiveRoutes:
    def test_inbox_archive_list(self, auth_client, db_session, archived_fax):
        resp = auth_client.get("/archive/in")
        assert resp.status_code == 200
        assert archived_fax.orig_fax_num.encode() in resp.data

    def test_outbox_archive_list(self, auth_client, db_session, archived_outbox_fax):
        resp = auth_client.get("/archive/out")
        assert resp.status_code == 200

    def test_restore_fax(self, auth_client, db_session, archived_fax):
        resp = auth_client.post(f"/archive/{archived_fax.id}/restore",
                                follow_redirects=False)
        assert resp.status_code == 302
        db_session.refresh(archived_fax)
        assert archived_fax.is_archived is False
```

### `tests/conftest.py` 추가 fixture
```python
@pytest.fixture
def inbox_fax(db_session, sample_user):
    from avantfax.models.fax import Fax
    fax = Fax(
        fax_path="/hylafax/recvd/fax001.tif",
        orig_fax_num="+821012345678",
        is_inbox=True,
        is_archived=False,
        user_id=sample_user.id,
    )
    db_session.add(fax)
    db_session.commit()
    return fax

@pytest.fixture
def archived_fax(db_session, sample_user):
    from avantfax.models.fax import Fax
    from datetime import datetime, timezone
    fax = Fax(
        fax_path="/hylafax/recvd/fax002.tif",
        orig_fax_num="+821099999999",
        is_inbox=True,
        is_archived=True,
        arch_stamp=datetime.now(timezone.utc),
        user_id=sample_user.id,
    )
    db_session.add(fax)
    db_session.commit()
    return fax

@pytest.fixture
def archived_outbox_fax(db_session, sample_user):
    from avantfax.models.fax import Fax
    from datetime import datetime, timezone
    fax = Fax(
        fax_path="/hylafax/sent/fax003.tif",
        orig_fax_num="+821011112222",
        is_inbox=False,
        is_archived=True,
        arch_stamp=datetime.now(timezone.utc),
        user_id=sample_user.id,
    )
    db_session.add(fax)
    db_session.commit()
    return fax

def _make_user(db_session, username, email):
    from avantfax.models.user import User
    user = User(username=username, email=email)
    user.set_password("pass123")
    db_session.add(user)
    db_session.commit()
    return user
```

---

## 페이지네이션

SQLAlchemy `db.paginate()` 사용, Jinja2 템플릿에서:
```html
{% for fax in pagination.items %}
  ...
{% endfor %}

{% if pagination.has_prev %}
  <a href="{{ url_for('inbox.index', page=pagination.prev_num) }}">Prev</a>
{% endif %}
{% if pagination.has_next %}
  <a href="{{ url_for('inbox.index', page=pagination.next_num) }}">Next</a>
{% endif %}
```

---

## 완료 기준
- [ ] 인박스 목록 (페이지네이션 포함) 정상 동작
- [ ] 아카이브된 팩스가 인박스에서 제외됨
- [ ] 할당, 노트, 아카이브, 삭제 각 동작 확인
- [ ] 비로그인 접근 시 로그인 페이지로 리다이렉트
- [ ] 삭제 권한 없는 사용자 403 응답
- [ ] 아웃박스, 아카이브 목록 동작
- [ ] 모든 테스트 통과 + 커버리지 90% 이상

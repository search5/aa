# Phase 9 — API (AJAX 엔드포인트)

## 목표
프론트엔드 JavaScript에서 호출하는 JSON API를 구현한다.
팩스 목록 갱신, 다건 조작, 주소록 자동완성, 모뎀 상태 등을 포함한다.

---

## 생성할 파일 목록

```
src/avantfax/
├── api/
│   ├── __init__.py
│   └── routes.py
└── templates/
    └── (변경 없음 — JS가 이 API를 호출)

tests/unit/
└── test_api_routes.py
```

---

## URL 구조

| Method | URL | 설명 | 인증 |
|--------|-----|------|------|
| GET | `/api/inbox` | 인박스 목록 (JSON) | 필요 |
| POST | `/api/faxes/delete` | 팩스 다건 삭제 | 필요 |
| POST | `/api/faxes/archive` | 팩스 다건 아카이브 | 필요 |
| POST | `/api/fax/<id>/note` | 팩스 노트 설정 | 필요 |
| GET | `/api/addressbook/search` | 주소록 자동완성 | 필요 |
| GET | `/api/emailbook/search` | 이메일 자동완성 | 필요 |
| GET | `/api/modems/status` | 모뎀 상태 목록 | 필요 |
| GET | `/api/distrolist/<id>/contacts` | 배포 목록 연락처 | 필요 |

---

## 응답 형식

모든 응답은 JSON:
```json
// 성공
{ "ok": true, "data": { ... } }

// 실패
{ "ok": false, "error": "메시지" }
```

---

## 구현 상세

### `src/avantfax/api/__init__.py`
```python
from flask import Blueprint

api_bp = Blueprint("api", __name__, url_prefix="/api")

from . import routes  # noqa
```

### `src/avantfax/api/routes.py`
```python
import subprocess
from flask import request, jsonify
from avantfax.extensions import db
from avantfax.models.fax import Fax
from avantfax.models.address_book import AddressBookFax, AddressBookEmail
from avantfax.models.modem import Modem
from avantfax.models.distribution_list import DistributionList
from avantfax.auth.decorators import login_required
from avantfax.auth.utils import get_current_user
from datetime import datetime, timezone
from . import api_bp

# ── 인박스 ──────────────────────────────────────────────────

@api_bp.get("/inbox")
@login_required
def inbox_list():
    """인박스 팩스 목록을 JSON으로 반환 (AJAX 갱신용)"""
    user = get_current_user()
    query = db.select(Fax).where(Fax.is_inbox == True, Fax.is_archived == False)
    if not user.is_superuser and not user.any_modem:
        query = query.where(Fax.user_id == user.id)

    faxes = db.session.scalars(query.order_by(Fax.last_operation.desc())).all()
    return jsonify(ok=True, data=[_fax_to_dict(f) for f in faxes])

# ── 다건 조작 ────────────────────────────────────────────────

@api_bp.post("/faxes/delete")
@login_required
def bulk_delete():
    """ids: [1, 2, 3] 형식의 JSON 배열"""
    data = request.get_json(silent=True)
    if not data or "ids" not in data:
        return jsonify(ok=False, error="ids required"), 400

    user = get_current_user()
    if not (user.can_delete or user.is_admin or user.is_superuser):
        return jsonify(ok=False, error="Forbidden"), 403

    ids = [int(i) for i in data["ids"] if str(i).isdigit()]
    faxes = db.session.scalars(db.select(Fax).where(Fax.id.in_(ids))).all()
    for fax in faxes:
        db.session.delete(fax)
    db.session.commit()
    return jsonify(ok=True, data={"deleted": len(faxes)})

@api_bp.post("/faxes/archive")
@login_required
def bulk_archive():
    data = request.get_json(silent=True)
    if not data or "ids" not in data:
        return jsonify(ok=False, error="ids required"), 400

    ids = [int(i) for i in data["ids"] if str(i).isdigit()]
    faxes = db.session.scalars(db.select(Fax).where(Fax.id.in_(ids))).all()
    now = datetime.now(timezone.utc)
    for fax in faxes:
        fax.is_archived = True
        fax.arch_stamp = now
    db.session.commit()
    return jsonify(ok=True, data={"archived": len(faxes)})

# ── 노트 설정 ────────────────────────────────────────────────

@api_bp.post("/fax/<int:fax_id>/note")
@login_required
def set_note(fax_id: int):
    fax = db.get_or_404(Fax, fax_id)
    data = request.get_json(silent=True) or {}
    fax.description = str(data.get("note", ""))[:1000]  # 길이 제한
    db.session.commit()
    return jsonify(ok=True, data={"note": fax.description})

# ── 주소록 자동완성 ───────────────────────────────────────────

@api_bp.get("/addressbook/search")
@login_required
def addressbook_search():
    """q 파라미터로 이름 또는 팩스번호 검색, 최대 20건"""
    q = request.args.get("q", "").strip()
    if len(q) < 1:
        return jsonify(ok=True, data=[])

    like = f"%{q}%"
    contacts = db.session.scalars(
        db.select(AddressBookFax)
        .where(
            db.or_(
                AddressBookFax.to_person.ilike(like),
                AddressBookFax.fax_number.ilike(like),
            )
        )
        .limit(20)
    ).all()
    return jsonify(ok=True, data=[
        {"id": c.id, "label": f"{c.to_person or ''} ({c.fax_number})",
         "fax_number": c.fax_number}
        for c in contacts
    ])

@api_bp.get("/emailbook/search")
@login_required
def emailbook_search():
    q = request.args.get("q", "").strip()
    if len(q) < 1:
        return jsonify(ok=True, data=[])

    like = f"%{q}%"
    contacts = db.session.scalars(
        db.select(AddressBookEmail)
        .where(
            db.or_(
                AddressBookEmail.contact_name.ilike(like),
                AddressBookEmail.contact_email.ilike(like),
            )
        )
        .limit(20)
    ).all()
    return jsonify(ok=True, data=[
        {"id": c.id, "label": f"{c.contact_name or ''} <{c.contact_email}>",
         "email": c.contact_email}
        for c in contacts
    ])

# ── 모뎀 상태 ────────────────────────────────────────────────

@api_bp.get("/modems/status")
@login_required
def modem_status():
    """HylaFAX faxstat 명령으로 모뎀 상태 조회"""
    modems = db.session.scalars(db.select(Modem)).all()
    statuses = []
    for modem in modems:
        statuses.append({
            "device": modem.device,
            "alias": modem.alias,
            "status": _get_modem_status(modem.device),
        })
    return jsonify(ok=True, data=statuses)

def _get_modem_status(device: str) -> str:
    try:
        result = subprocess.run(
            ["faxstat", "-h", "localhost"], capture_output=True, text=True, timeout=5
        )
        for line in result.stdout.splitlines():
            if device in line:
                return "busy" if "Receiving" in line or "Sending" in line else "ready"
        return "ready"
    except (subprocess.TimeoutExpired, FileNotFoundError):
        return "unknown"

# ── 배포 목록 연락처 ──────────────────────────────────────────

@api_bp.get("/distrolist/<int:list_id>/contacts")
@login_required
def distrolist_contacts(list_id: int):
    dl = db.get_or_404(DistributionList, list_id)
    import json
    try:
        ids = json.loads(dl.list_data or "[]")
    except (json.JSONDecodeError, TypeError):
        ids = []
    contacts = db.session.scalars(
        db.select(AddressBookFax).where(AddressBookFax.id.in_(ids))
    ).all()
    return jsonify(ok=True, data=[
        {"id": c.id, "fax_number": c.fax_number, "to_person": c.to_person}
        for c in contacts
    ])

# ── 헬퍼 ────────────────────────────────────────────────────

def _fax_to_dict(fax: Fax) -> dict:
    return {
        "id": fax.id,
        "fax_path": fax.fax_path,
        "orig_fax_num": fax.orig_fax_num,
        "pages": fax.pages,
        "description": fax.description,
        "is_inbox": fax.is_inbox,
        "is_archived": fax.is_archived,
        "last_operation": fax.last_operation.isoformat() if fax.last_operation else None,
    }
```

---

## 테스트 (TDD — 먼저 작성)

### `tests/unit/test_api_routes.py`
```python
import json
import pytest

class TestInboxApi:
    def test_requires_auth(self, client):
        resp = client.get("/api/inbox")
        assert resp.status_code == 302  # 로그인 페이지로

    def test_returns_inbox_faxes(self, auth_client, inbox_fax):
        resp = auth_client.get("/api/inbox")
        assert resp.status_code == 200
        data = resp.get_json()
        assert data["ok"] is True
        ids = [f["id"] for f in data["data"]]
        assert inbox_fax.id in ids

    def test_excludes_archived(self, auth_client, archived_fax):
        resp = auth_client.get("/api/inbox")
        ids = [f["id"] for f in resp.get_json()["data"]]
        assert archived_fax.id not in ids

class TestBulkDelete:
    def test_requires_permission(self, auth_client, inbox_fax):
        # 일반 사용자(can_delete=False)는 거부
        resp = auth_client.post("/api/faxes/delete",
                                json={"ids": [inbox_fax.id]},
                                content_type="application/json")
        assert resp.status_code == 403

    def test_admin_can_bulk_delete(self, admin_client, db_session, inbox_fax):
        fax_id = inbox_fax.id
        resp = admin_client.post("/api/faxes/delete",
                                 json={"ids": [fax_id]},
                                 content_type="application/json")
        assert resp.status_code == 200
        data = resp.get_json()
        assert data["ok"] is True
        assert data["data"]["deleted"] == 1
        from avantfax.models.fax import Fax
        assert db_session.get(Fax, fax_id) is None

    def test_missing_ids_returns_400(self, admin_client):
        resp = admin_client.post("/api/faxes/delete",
                                 json={},
                                 content_type="application/json")
        assert resp.status_code == 400

class TestBulkArchive:
    def test_archive_multiple_faxes(self, auth_client, db_session, inbox_fax):
        resp = auth_client.post("/api/faxes/archive",
                                json={"ids": [inbox_fax.id]},
                                content_type="application/json")
        assert resp.status_code == 200
        db_session.refresh(inbox_fax)
        assert inbox_fax.is_archived is True
        assert inbox_fax.arch_stamp is not None

class TestSetNote:
    def test_set_note_success(self, auth_client, db_session, inbox_fax):
        resp = auth_client.post(f"/api/fax/{inbox_fax.id}/note",
                                json={"note": "Important"},
                                content_type="application/json")
        assert resp.status_code == 200
        data = resp.get_json()
        assert data["data"]["note"] == "Important"
        db_session.refresh(inbox_fax)
        assert inbox_fax.description == "Important"

    def test_note_truncated_at_1000(self, auth_client, inbox_fax):
        long_note = "A" * 1500
        resp = auth_client.post(f"/api/fax/{inbox_fax.id}/note",
                                json={"note": long_note},
                                content_type="application/json")
        assert resp.status_code == 200
        assert len(resp.get_json()["data"]["note"]) <= 1000

class TestAddressBookSearch:
    def test_search_by_person_name(self, auth_client, db_session):
        from avantfax.models.address_book import AddressBook, AddressBookFax
        ab = AddressBook(company="SearchCo"); db_session.add(ab); db_session.flush()
        c = AddressBookFax(address_book_id=ab.id, fax_number="+1234", to_person="Alice Smith")
        db_session.add(c); db_session.commit()

        resp = auth_client.get("/api/addressbook/search?q=Alice")
        assert resp.status_code == 200
        data = resp.get_json()
        assert any("Alice" in item["label"] for item in data["data"])

    def test_empty_query_returns_empty(self, auth_client):
        resp = auth_client.get("/api/addressbook/search?q=")
        assert resp.get_json()["data"] == []

    def test_results_capped_at_20(self, auth_client, db_session):
        from avantfax.models.address_book import AddressBook, AddressBookFax
        ab = AddressBook(company="MassCo"); db_session.add(ab); db_session.flush()
        for i in range(25):
            db_session.add(AddressBookFax(
                address_book_id=ab.id, fax_number=f"+{i:020}", to_person=f"Person {i}"
            ))
        db_session.commit()

        resp = auth_client.get("/api/addressbook/search?q=Person")
        data = resp.get_json()
        assert len(data["data"]) <= 20

class TestModemStatus:
    def test_returns_modem_list(self, auth_client, db_session):
        from avantfax.models.modem import Modem
        m = Modem(device="ttyS0", alias="Main")
        db_session.add(m); db_session.commit()

        from unittest.mock import patch
        with patch("avantfax.api.routes._get_modem_status", return_value="ready"):
            resp = auth_client.get("/api/modems/status")
        assert resp.status_code == 200
        data = resp.get_json()
        assert any(m["device"] == "ttyS0" for m in data["data"])

class TestDistrolistContacts:
    def test_returns_contacts(self, auth_client, db_session, sample_user):
        import json
        from avantfax.models.address_book import AddressBook, AddressBookFax
        from avantfax.models.distribution_list import DistributionList

        ab = AddressBook(company="DL Co"); db_session.add(ab); db_session.flush()
        c = AddressBookFax(address_book_id=ab.id, fax_number="+999")
        db_session.add(c); db_session.flush()

        dl = DistributionList(
            list_name="My List",
            list_data=json.dumps([c.id]),
            last_mod_user_id=sample_user.id,
        )
        db_session.add(dl); db_session.commit()

        resp = auth_client.get(f"/api/distrolist/{dl.id}/contacts")
        assert resp.status_code == 200
        data = resp.get_json()
        assert any(item["fax_number"] == "+999" for item in data["data"])
```

---

## 완료 기준
- [ ] 인박스 JSON 목록 반환 (아카이브 제외)
- [ ] 다건 삭제 (권한 검사 포함)
- [ ] 다건 아카이브
- [ ] 노트 설정 (길이 제한 포함)
- [ ] 주소록/이메일북 자동완성 (대소문자 구분 없음, 최대 20건)
- [ ] 모뎀 상태 조회 (HylaFAX mock)
- [ ] 배포 목록 연락처 조회
- [ ] 미인증 요청 거부
- [ ] 모든 테스트 통과 + 커버리지 90% 이상

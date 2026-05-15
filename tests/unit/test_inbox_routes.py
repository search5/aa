import pytest
from avantfax.extensions import db as _db
from avantfax.models.user import User
from avantfax.models.fax import Fax
from avantfax.auth.utils import hash_password


def create_user(app, username="testuser", is_admin=False):
    with app.app_context():
        user = User(
            username=username,
            password_hash=hash_password("testpass"),
            email=f"{username}@test.com",
            is_admin=is_admin,
        )
        _db.session.add(user)
        _db.session.commit()
        return user.id


def create_fax(app, user_id=None, is_inbox=True, **kwargs):
    with app.app_context():
        fax = Fax(
            fax_path=kwargs.get("fax_path", f"/tmp/{is_inbox}_fax.tiff"),
            pages=kwargs.get("pages", 2),
            user_id=user_id,
            is_inbox=is_inbox,
            description=kwargs.get("description"),
            modem_dev=kwargs.get("modem_dev"),
            orig_fax_num=kwargs.get("orig_fax_num"),
        )
        _db.session.add(fax)
        _db.session.commit()
        return fax.id


def login(client, app, username="testuser"):
    with app.app_context():
        user = _db.session.query(User).filter_by(username=username).first()
        if not user:
            uid = create_user(app, username=username)
        else:
            uid = user.id
    client.post("/auth/login", json={"username": username, "password": "testpass"})
    return uid if isinstance(uid, int) else uid.id


class TestInboxList:
    def test_inbox_list_requires_auth(self, client):
        resp = client.get("/inbox/")
        assert resp.status_code == 401

    def test_inbox_list_empty(self, client, app):
        login(client, app)
        resp = client.get("/inbox/")
        assert resp.status_code == 200
        assert "No faxes" in resp.text

    def test_inbox_list_with_faxes(self, client, app):
        uid = login(client, app)
        create_fax(app, user_id=uid, is_inbox=True)
        create_fax(app, user_id=uid, is_inbox=True)
        create_fax(app, user_id=uid, is_inbox=False)

        resp = client.get("/inbox/")
        assert resp.status_code == 200
        assert resp.text is not None

    def test_inbox_list_pagination(self, client, app):
        uid = login(client, app)
        for i in range(5):
            create_fax(app, user_id=uid, is_inbox=True, fax_path=f"/tmp/inbox_{i}.tiff")

        resp = client.get("/inbox/?per_page=2")
        assert resp.status_code == 200

    def test_inbox_list_page_2(self, client, app):
        uid = login(client, app)
        for i in range(5):
            create_fax(app, user_id=uid, is_inbox=True, fax_path=f"/tmp/inbox_{i}.tiff")

        resp = client.get("/inbox/?per_page=2&page=2")
        assert resp.status_code == 200


class TestInboxAssign:
    def test_assign_fax(self, client, app):
        user = login(client, app)
        target_id = None
        fax_id = None
        with app.app_context():
            target = User(
                username="targetuser",
                password_hash=hash_password("pass"),
                email="target@test.com",
            )
            _db.session.add(target)
            _db.session.commit()
            target_id = target.id
            fax_id = create_fax(app, user_id=None, is_inbox=True)

        resp = client.post(
            f"/inbox/{fax_id}/assign",
            json={"user_id": target_id},
        )
        assert resp.status_code == 200
        assert resp.json["user_id"] == target_id

    def test_assign_fax_requires_auth(self, client, app):
        create_fax(app, is_inbox=True)
        resp = client.post("/inbox/1/assign", json={"user_id": 1})
        assert resp.status_code == 401


class TestInboxNote:
    def test_set_note(self, client, app):
        uid = login(client, app)
        fax_id = create_fax(app, user_id=uid, is_inbox=True)

        resp = client.post(
            f"/inbox/{fax_id}/note",
            json={"description": "This is a note"},
        )
        assert resp.status_code == 200
        assert resp.json["description"] == "This is a note"

    def test_set_note_empty(self, client, app):
        uid = login(client, app)
        fax_id = create_fax(app, user_id=uid, is_inbox=True)

        resp = client.post(
            f"/inbox/{fax_id}/note",
            json={"description": ""},
        )
        assert resp.status_code == 200
        assert resp.json["description"] == ""


class TestInboxDelete:
    def test_delete_fax(self, client, app):
        uid = login(client, app, username="deleteuser")
        fax_id = create_fax(app, user_id=uid, is_inbox=True)

        resp = client.delete(f"/inbox/{fax_id}")
        assert resp.status_code == 200

        with app.app_context():
            deleted = _db.session.get(Fax, fax_id)
            assert deleted is None

    def test_delete_fax_requires_auth(self, client, app):
        create_fax(app, is_inbox=True)
        resp = client.delete("/inbox/1")
        assert resp.status_code == 401


class TestInboxArchive:
    def test_archive_fax(self, client, app):
        uid = login(client, app)
        fax_id = create_fax(app, user_id=uid, is_inbox=True)

        resp = client.post(f"/inbox/{fax_id}/archive")
        assert resp.status_code in (200, 302)

        with app.app_context():
            archived = _db.session.get(Fax, fax_id)
            assert archived.is_inbox is False

    def test_archive_fax_requires_auth(self, client, app):
        create_fax(app, is_inbox=True)
        resp = client.post("/inbox/1/archive")
        assert resp.status_code == 401

from avantfax.extensions import db as _db
from avantfax.models.user import User
from avantfax.models.fax import Fax
from avantfax.auth.utils import hash_password


def create_user(app, username="testuser"):
    with app.app_context():
        user = User(
            username=username,
            password_hash=hash_password("testpass"),
            email=f"{username}@test.com",
        )
        _db.session.add(user)
        _db.session.commit()
        return user.id


def create_fax(app, user_id=None, is_inbox=False, **kwargs):
    with app.app_context():
        fax = Fax(
            fax_path=kwargs.get("fax_path", "/tmp/archive_fax.tiff"),
            pages=kwargs.get("pages", 2),
            user_id=user_id,
            is_inbox=is_inbox,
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


class TestArchiveList:
    def test_archive_list_requires_auth(self, client):
        resp = client.get("/archive/")
        assert resp.status_code == 401

    def test_archive_list_empty(self, client, app):
        login(client, app)
        resp = client.get("/archive/")
        assert resp.status_code == 200

    def test_archive_list_all(self, client, app):
        uid = login(client, app)
        create_fax(app, user_id=uid, is_inbox=False)
        create_fax(app, user_id=uid, is_inbox=False)
        create_fax(app, user_id=uid, is_inbox=True)

        resp = client.get("/archive/")
        assert resp.status_code == 200

    def test_archive_list_inbox_only(self, client, app):
        uid = login(client, app)
        create_fax(app, user_id=uid, is_inbox=True)

        resp = client.get("/archive/?type=inbox")
        assert resp.status_code == 200

    def test_archive_list_outbox_only(self, client, app):
        uid = login(client, app)
        create_fax(app, user_id=uid, is_inbox=False)

        resp = client.get("/archive/?type=outbox")
        assert resp.status_code == 200

    def test_archive_list_pagination(self, client, app):
        uid = login(client, app)
        for i in range(5):
            create_fax(app, user_id=uid, is_inbox=True, fax_path=f"/tmp/arch_{i}.tiff")

        resp = client.get("/archive/?per_page=2")
        assert resp.status_code == 200

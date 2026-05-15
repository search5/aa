from avantfax.extensions import db as _db
from avantfax.models.user import User
from avantfax.models.modem import Modem
from avantfax.models.routing import DIDRoute, BarcodeRoute
from avantfax.models.category import FaxCategory
from avantfax.models.cover import CoverPage
from avantfax.models.config import DynConf
from avantfax.models.syslog import SysLog
from avantfax.auth.utils import hash_password


def create_admin(app, username="admin"):
    with app.app_context():
        user = User(
            username=username,
            password_hash=hash_password("adminpass"),
            email=f"{username}@test.com",
            is_admin=True,
        )
        _db.session.add(user)
        _db.session.commit()
        return user.id


def create_user(app, username="regular"):
    with app.app_context():
        user = User(
            username=username,
            password_hash=hash_password("pass"),
            email=f"{username}@test.com",
            is_admin=False,
        )
        _db.session.add(user)
        _db.session.commit()
        return user.id


def login_admin(client, app):
    with app.app_context():
        user = _db.session.query(User).filter_by(username="admin").first()
        if not user:
            uid = create_admin(app)
        else:
            uid = user.id
    client.post("/auth/login", json={"username": "admin", "password": "adminpass"})
    return uid if isinstance(uid, int) else uid.id


def login_user(client, app):
    with app.app_context():
        user = _db.session.query(User).filter_by(username="regular").first()
        if not user:
            uid = create_user(app)
        else:
            uid = user.id
    client.post("/auth/login", json={"username": "regular", "password": "pass"})
    return uid if isinstance(uid, int) else uid.id


class TestAdminUserManagement:
    def test_list_users_requires_admin(self, client, app):
        login_user(client, app)
        resp = client.get("/admin/users/")
        assert resp.status_code == 403

    def test_list_users_success(self, client, app):
        login_admin(client, app)
        resp = client.get("/admin/users/")
        assert resp.status_code == 200
        assert "User" in resp.text

    def test_create_user(self, client, app):
        login_admin(client, app)
        resp = client.post(
            "/admin/users/",
            json={
                "username": "newuser",
                "password": "newpass123",
                "email": "new@test.com",
            },
        )
        assert resp.status_code == 201
        assert resp.json["username"] == "newuser"

    def test_toggle_user(self, client, app):
        login_admin(client, app)
        uid = create_user(app, "toggler")
        resp = client.post(f"/admin/users/{uid}/toggle")
        assert resp.status_code in (200, 302)
        with app.app_context():
            user = _db.session.get(User, uid)
            assert user.acc_enabled is False


class TestAdminModem:
    def test_list_modems_success(self, client, app):
        login_admin(client, app)
        resp = client.get("/admin/modems/")
        assert resp.status_code == 200

    def test_create_modem(self, client, app):
        login_admin(client, app)
        resp = client.post(
            "/admin/modems/",
            json={"device": "ttyS0", "alias": "FAX Modem"},
        )
        assert resp.status_code == 201

    def test_delete_modem(self, client, app):
        login_admin(client, app)
        with app.app_context():
            m = Modem(device="ttyS1")
            _db.session.add(m)
            _db.session.commit()
            mid = m.id
        resp = client.delete(f"/admin/modems/{mid}")
        assert resp.status_code == 200


class TestAdminDIDRoute:
    def test_create_did_route(self, client, app):
        login_admin(client, app)
        resp = client.post(
            "/admin/did-routes/",
            json={"route_code": "1234", "alias": "Main"},
        )
        assert resp.status_code in (200, 201, 302)

    def test_delete_did_route(self, client, app):
        login_admin(client, app)
        with app.app_context():
            r = DIDRoute(route_code="5678")
            _db.session.add(r)
            _db.session.commit()
            rid = r.id
        resp = client.delete(f"/admin/did-routes/{rid}")
        assert resp.status_code == 200


class TestAdminBarcodeRoute:
    def test_create_barcode_route(self, client, app):
        login_admin(client, app)
        resp = client.post(
            "/admin/barcode-routes/",
            json={"barcode": "ABC", "alias": "Barcode1"},
        )
        assert resp.status_code == 201


class TestAdminCategory:
    def test_create_category(self, client, app):
        login_admin(client, app)
        resp = client.post(
            "/admin/categories/",
            json={"name": "General"},
        )
        assert resp.status_code == 201

    def test_delete_category(self, client, app):
        login_admin(client, app)
        with app.app_context():
            c = FaxCategory(name="Temp")
            _db.session.add(c)
            _db.session.commit()
            cid = c.id
        resp = client.delete(f"/admin/categories/{cid}")
        assert resp.status_code == 200


class TestAdminCoverPage:
    def test_create_cover_page(self, client, app):
        login_admin(client, app)
        resp = client.post(
            "/admin/cover-pages/",
            json={"title": "Standard", "file": "standard.ps"},
        )
        assert resp.status_code == 201

    def test_delete_cover_page(self, client, app):
        login_admin(client, app)
        with app.app_context():
            cp = CoverPage(title="Test", file="test.ps")
            _db.session.add(cp)
            _db.session.commit()
            cpid = cp.id
        resp = client.delete(f"/admin/cover-pages/{cpid}")
        assert resp.status_code == 200


class TestAdminDynConf:
    def test_list_dynconf(self, client, app):
        login_admin(client, app)
        with app.app_context():
            _db.session.add(DynConf(device="modem1", call_id="+123"))
            _db.session.commit()
        resp = client.get("/admin/dynconf/")
        assert resp.status_code == 200

    def test_create_dynconf(self, client, app):
        login_admin(client, app)
        resp = client.post(
            "/admin/dynconf/",
            json={"device": "modem2", "call_id": "+456"},
        )
        assert resp.status_code in (200, 201, 302)


class TestAdminSysLog:
    def test_list_syslog(self, client, app):
        login_admin(client, app)
        resp = client.get("/admin/syslog/")
        assert resp.status_code == 200

    def test_list_syslog_requires_admin(self, client, app):
        login_user(client, app)
        resp = client.get("/admin/syslog/")
        assert resp.status_code == 403

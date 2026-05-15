from avantfax.extensions import db as _db
from avantfax.models.user import User
from avantfax.auth.utils import hash_password


def create_user(app, username="testuser"):
    with app.app_context():
        user = User(
            username=username,
            password_hash=hash_password("testpass"),
            email=f"{username}@test.com",
            name="Test User",
            language="en",
        )
        _db.session.add(user)
        _db.session.commit()
        return user.id


def login(client, app, username="testuser"):
    with app.app_context():
        user = _db.session.query(User).filter_by(username=username).first()
        if not user:
            uid = create_user(app, username=username)
        else:
            uid = user.id
    client.post("/auth/login", json={"username": username, "password": "testpass"})
    return uid if isinstance(uid, int) else uid.id


class TestSettingsGet:
    def test_settings_requires_auth(self, client):
        resp = client.get("/settings/")
        assert resp.status_code == 401

    def test_settings_get(self, client, app):
        uid = login(client, app)
        resp = client.get("/settings/")
        assert resp.status_code == 200
        assert "Settings" in resp.text or "settings" in resp.text


class TestSettingsUpdate:
    def test_update_name(self, client, app):
        uid = login(client, app)
        resp = client.post(
            "/settings/",
            json={"name": "New Name"},
        )
        assert resp.status_code == 200
        assert resp.json["user"]["name"] == "New Name"

    def test_update_language(self, client, app):
        uid = login(client, app)
        resp = client.post(
            "/settings/",
            json={"language": "ko"},
        )
        assert resp.status_code == 200
        assert resp.json["user"]["language"] == "ko"

    def test_update_email_sig(self, client, app):
        uid = login(client, app)
        resp = client.post(
            "/settings/",
            json={"email_sig": "Best regards"},
        )
        assert resp.status_code == 200
        assert resp.json["user"]["email_sig"] == "Best regards"

    def test_update_from_info(self, client, app):
        uid = login(client, app)
        resp = client.post(
            "/settings/",
            json={
                "from_company": "My Corp",
                "from_location": "Seoul",
                "from_faxnumber": "+8212345678",
            },
        )
        assert resp.status_code == 200
        assert resp.json["user"]["from_company"] == "My Corp"


class TestHealthz:
    def test_healthz(self, client):
        resp = client.get("/healthz")
        assert resp.status_code == 200
        assert resp.json["status"] == "ok"


class TestErrorPages:
    def test_404_json(self, client):
        resp = client.get("/nonexistent-path")
        assert resp.status_code == 404
        assert "error" in resp.json

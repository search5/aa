import pytest
from datetime import date
from avantfax.app import create_app
from avantfax.extensions import db as _db
from avantfax.models.user import User, UserPassword
from avantfax.auth.utils import hash_password


class TestLoginRoute:
    def test_login_get(self, client):
        resp = client.get("/auth/login")
        assert resp.status_code == 200

    def test_login_post_success(self, client, app):
        with app.app_context():
            user = User(
                username="routeuser",
                password_hash=hash_password("testpass"),
                email="route@test.com",
            )
            _db.session.add(user)
            _db.session.commit()

        resp = client.post(
            "/auth/login",
            json={"username": "routeuser", "password": "testpass"},
        )
        assert resp.status_code == 200
        assert resp.json["user"]["username"] == "routeuser"

    def test_login_post_wrong_password(self, client, app):
        with app.app_context():
            user = User(
                username="wrongpw",
                password_hash=hash_password("correct"),
                email="wrong@test.com",
            )
            _db.session.add(user)
            _db.session.commit()

        resp = client.post(
            "/auth/login",
            json={"username": "wrongpw", "password": "wrong"},
        )
        assert resp.status_code == 401

    def test_login_post_nonexistent_user(self, client):
        resp = client.post(
            "/auth/login",
            json={"username": "nobody", "password": "test"},
        )
        assert resp.status_code == 401

    def test_login_post_missing_fields(self, client):
        resp = client.post("/auth/login", json={})
        assert resp.status_code in (400, 401)

    def test_login_post_disabled_user(self, client, app):
        with app.app_context():
            user = User(
                username="disabled_user",
                password_hash=hash_password("testpass"),
                email="disabled@test.com",
                acc_enabled=False,
            )
            _db.session.add(user)
            _db.session.commit()

        resp = client.post(
            "/auth/login",
            json={"username": "disabled_user", "password": "testpass"},
        )
        assert resp.status_code == 401

    def test_login_post_expired_password(self, client, app):
        with app.app_context():
            user = User(
                username="expiredpw",
                password_hash=hash_password("testpass"),
                email="expired@test.com",
                pwd_expire=date(2020, 1, 1),
            )
            _db.session.add(user)
            _db.session.commit()

        resp = client.post(
            "/auth/login",
            json={"username": "expiredpw", "password": "testpass"},
        )
        assert resp.status_code == 200
        assert resp.json["password_expired"] is True
        assert resp.json["redirect"] == "/auth/change-password"


class TestLogoutRoute:
    def test_logout(self, client):
        resp = client.get("/auth/logout")
        assert resp.status_code in (200, 302)


class TestChangePasswordRoute:
    def test_change_password_get_requires_login(self, client):
        resp = client.get("/auth/change-password")
        assert resp.status_code == 401

    def test_change_password_get(self, client, app):
        with app.app_context():
            user = User(
                username="changepw",
                password_hash=hash_password("testpass"),
                email="cp@test.com",
            )
            _db.session.add(user)
            _db.session.commit()

        client.post(
            "/auth/login",
            json={"username": "changepw", "password": "testpass"},
        )
        resp = client.get("/auth/change-password")
        assert resp.status_code == 200

    def test_change_password_success(self, client, app):
        with app.app_context():
            user = User(
                username="cp_success",
                password_hash=hash_password("oldpass123"),
                email="cp_s@test.com",
            )
            _db.session.add(user)
            _db.session.commit()

        client.post(
            "/auth/login",
            json={"username": "cp_success", "password": "oldpass123"},
        )
        resp = client.post(
            "/auth/change-password",
            json={
                "current_password": "oldpass123",
                "new_password": "newpass123",
                "confirm_password": "newpass123",
            },
        )
        assert resp.status_code == 200
        assert resp.json["message"] == "Password changed successfully"

    def test_change_password_wrong_current(self, client, app):
        with app.app_context():
            user = User(
                username="cp_wrong",
                password_hash=hash_password("correct"),
                email="cp_w@test.com",
            )
            _db.session.add(user)
            _db.session.commit()

        client.post(
            "/auth/login",
            json={"username": "cp_wrong", "password": "correct"},
        )
        resp = client.post(
            "/auth/change-password",
            json={
                "current_password": "wrong",
                "new_password": "newpass123",
                "confirm_password": "newpass123",
            },
        )
        assert resp.status_code == 401

    def test_change_password_mismatch(self, client, app):
        with app.app_context():
            user = User(
                username="cp_mismatch",
                password_hash=hash_password("oldpass"),
                email="cp_m@test.com",
            )
            _db.session.add(user)
            _db.session.commit()

        client.post(
            "/auth/login",
            json={"username": "cp_mismatch", "password": "oldpass"},
        )
        resp = client.post(
            "/auth/change-password",
            json={
                "current_password": "oldpass",
                "new_password": "newpass1",
                "confirm_password": "newpass2",
            },
        )
        assert resp.status_code == 400
        assert "do not match" in resp.json["error"]

    def test_change_password_too_short(self, client, app):
        with app.app_context():
            user = User(
                username="cp_short",
                password_hash=hash_password("oldpass123"),
                email="cp_s@test.com",
            )
            _db.session.add(user)
            _db.session.commit()

        client.post(
            "/auth/login",
            json={"username": "cp_short", "password": "oldpass123"},
        )
        resp = client.post(
            "/auth/change-password",
            json={
                "current_password": "oldpass123",
                "new_password": "short",
                "confirm_password": "short",
            },
        )
        assert resp.status_code == 400
        assert "at least 8" in resp.json["error"]


class TestForgotRoute:
    def test_forgot_get(self, client):
        resp = client.get("/auth/forgot")
        assert resp.status_code == 200

    def test_forgot_post(self, client):
        resp = client.post(
            "/auth/forgot",
            json={"email": "test@example.com"},
        )
        assert resp.status_code == 200

    def test_forgot_post_missing_email(self, client):
        resp = client.post("/auth/forgot", json={})
        assert resp.status_code == 400


class TestDecorators:
    def test_login_required_blocks_anonymous(self, client):
        resp = client.get("/auth/change-password")
        assert resp.status_code == 401

    def test_login_required_allows_authenticated(self, client, app):
        with app.app_context():
            user = User(
                username="deco_user",
                password_hash=hash_password("testpass"),
                email="deco@test.com",
            )
            _db.session.add(user)
            _db.session.commit()

        client.post(
            "/auth/login",
            json={"username": "deco_user", "password": "testpass"},
        )
        resp = client.get("/auth/change-password")
        assert resp.status_code == 200

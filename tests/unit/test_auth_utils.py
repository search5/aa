import pytest
from datetime import date, datetime
from unittest.mock import patch, MagicMock

from avantfax.auth.utils import (
    hash_password,
    verify_password,
    login_user,
    logout_user,
    get_current_user,
    is_password_expired,
    check_password_reuse,
)
from avantfax.models.user import User, UserPassword
from avantfax.extensions import db


class TestPasswordHashing:
    def test_hash_and_verify(self):
        password = "SecurePass123!"
        hashed = hash_password(password)
        assert hashed != password.encode()
        assert verify_password(password, hashed) is True

    def test_verify_wrong_password(self):
        hashed = hash_password("correct_password")
        assert verify_password("wrong_password", hashed) is False

    def test_hash_is_bytes(self):
        hashed = hash_password("test")
        assert isinstance(hashed, bytes)


class TestLoginUser:
    def test_login_sets_session(self, app):
        with app.app_context():
            user = User(
                username="logintest",
                password_hash=hash_password("testpass"),
                email="login@test.com",
            )
            db.session.add(user)
            db.session.commit()

            mock_session = {}
            login_user(mock_session, user)

            assert mock_session["user_id"] == user.id
            assert mock_session["username"] == "logintest"
            assert mock_session["is_admin"] is False
            assert "logged_in_at" in mock_session
            assert "csrf_token" in mock_session

    def test_login_updates_last_login(self, app):
        with app.app_context():
            user = User(
                username="loginupdate",
                password_hash=hash_password("testpass"),
                email="login2@test.com",
            )
            db.session.add(user)
            db.session.commit()

            mock_session = {}
            login_user(mock_session, user, ip="192.168.1.1")

            saved = db.session.get(User, user.id)
            assert saved.last_login is not None
            assert saved.last_ip == "192.168.1.1"


class TestLogoutUser:
    def test_logout_clears_session(self):
        session = {"user_id": 1, "username": "test", "is_admin": False}
        logout_user(session)
        assert "user_id" not in session
        assert "username" not in session
        assert "is_admin" not in session


class TestGetCurrentUser:
    def test_get_current_user(self, app):
        with app.app_context():
            user = User(
                username="currentuser",
                password_hash=hash_password("testpass"),
                email="current@test.com",
            )
            db.session.add(user)
            db.session.commit()

            session = {"user_id": user.id}
            result = get_current_user(session)
            assert result is not None
            assert result.username == "currentuser"

    def test_get_current_user_none_if_not_logged_in(self, app):
        with app.app_context():
            assert get_current_user({}) is None

    def test_get_current_user_none_if_invalid_id(self, app):
        with app.app_context():
            assert get_current_user({"user_id": 99999}) is None


class TestPasswordExpired:
    def test_password_not_expired(self, app):
        with app.app_context():
            user = User(
                username="notexpired",
                password_hash=hash_password("testpass"),
                email="ne@test.com",
                pwd_expire=date(2099, 12, 31),
            )
            assert is_password_expired(user) is False

    def test_password_expired(self, app):
        with app.app_context():
            user = User(
                username="expired",
                password_hash=hash_password("testpass"),
                email="e@test.com",
                pwd_expire=date(2020, 1, 1),
            )
            assert is_password_expired(user) is True

    def test_no_expiry_set(self, app):
        with app.app_context():
            user = User(
                username="noexpiry",
                password_hash=hash_password("testpass"),
                email="ne@test.com",
            )
            assert is_password_expired(user) is False


class TestPasswordReuse:
    def test_reuse_detected(self, app):
        with app.app_context():
            user = User(
                username="reusecheck",
                password_hash=hash_password("newpass"),
                email="reuse@test.com",
            )
            db.session.add(user)
            db.session.commit()

            db.session.add(
                UserPassword(user_id=user.id, pwd_hash=hash_password("oldpass").decode())
            )
            db.session.commit()

            assert check_password_reuse(user.id, "oldpass", db.session) is True

    def test_no_reuse(self, app):
        with app.app_context():
            user = User(
                username="noreuse",
                password_hash=hash_password("newpass"),
                email="nr@test.com",
            )
            db.session.add(user)
            db.session.commit()

            db.session.add(
                UserPassword(user_id=user.id, pwd_hash=hash_password("different").decode())
            )
            db.session.commit()

            assert check_password_reuse(user.id, "brandnew", db.session) is False

    def test_no_history(self, app):
        with app.app_context():
            user = User(
                username="nohist",
                password_hash=hash_password("pass"),
                email="nh@test.com",
            )
            db.session.add(user)
            db.session.commit()

            assert check_password_reuse(user.id, "anything", db.session) is False

import pytest
from datetime import date, datetime
from avantfax.extensions import db
from avantfax.models.user import User, UserPassword


class TestUserModel:
    def test_create_user(self, app):
        with app.app_context():
            user = User(
                username="testuser",
                password_hash=b"$2b$12$abcdefghijklmnopqrstuv",
                email="test@example.com",
                name="Test User",
            )
            db.session.add(user)
            db.session.commit()

            saved = db.session.get(User, user.id)
            assert saved is not None
            assert saved.username == "testuser"
            assert saved.email == "test@example.com"
            assert saved.name == "Test User"

    def test_user_required_fields(self, app):
        with app.app_context():
            user = User(username="required", password_hash=b"hash", email="e@e.com")
            db.session.add(user)
            db.session.commit()
            assert user.id is not None

    def test_user_defaults(self, app):
        with app.app_context():
            user = User(
                username="defaults", password_hash=b"hash", email="e@e.com"
            )
            db.session.add(user)
            db.session.commit()
            saved = db.session.get(User, user.id)
            assert saved.fax_per_page_inbox == 15
            assert saved.fax_per_page_archive == 15
            assert saved.is_superuser is False
            assert saved.can_delete is False
            assert saved.is_admin is False
            assert saved.language == "en"
            assert saved.acc_enabled is True
            assert saved.deleted is False
            assert saved.any_modem is False
            assert saved.was_reset is False
            assert saved.pwd_reuse is False

    def test_user_opt_fields_nullable(self, app):
        with app.app_context():
            user = User(
                username="nullable", password_hash=b"hash", email="e@e.com"
            )
            assert user.user_tsi is None
            assert user.from_company is None
            assert user.from_location is None
            assert user.from_voicenumber is None
            assert user.from_faxnumber is None
            assert user.coverpage_id is None
            assert user.email_sig is None
            assert user.modem_devs is None
            assert user.did_routing is None
            assert user.fax_cats is None
            assert user.pwd_expire is None
            assert user.pwd_cycle is None
            assert user.last_login is None
            assert user.last_ip is None

    def test_user_unique_username(self, app):
        with app.app_context():
            user1 = User(
                username="unique", password_hash=b"hash", email="e1@e.com"
            )
            db.session.add(user1)
            db.session.commit()

            user2 = User(
                username="unique", password_hash=b"hash", email="e2@e.com"
            )
            db.session.add(user2)
            with pytest.raises(Exception):
                db.session.commit()

    def test_user_relationship_passwords(self, app):
        with app.app_context():
            user = User(
                username="reltest", password_hash=b"hash", email="e@e.com"
            )
            db.session.add(user)
            db.session.commit()

            pwd = UserPassword(user_id=user.id, pwd_hash="old_hash_1")
            db.session.add(pwd)
            db.session.commit()

            assert user.password_history.count() == 1
            assert user.password_history[0].pwd_hash == "old_hash_1"

    def test_user_cascade_delete(self, app):
        with app.app_context():
            user = User(
                username="cascade", password_hash=b"hash", email="e@e.com"
            )
            db.session.add(user)
            db.session.commit()
            uid = user.id

            db.session.add(UserPassword(user_id=uid, pwd_hash="h1"))
            db.session.add(UserPassword(user_id=uid, pwd_hash="h2"))
            db.session.commit()

            db.session.delete(user)
            db.session.commit()

            assert db.session.get(User, uid) is None
            assert db.session.query(UserPassword).filter_by(user_id=uid).count() == 0


class TestUserPasswordModel:
    def test_create_password(self, app):
        with app.app_context():
            user = User(
                username="pwdtest", password_hash=b"hash", email="e@e.com"
            )
            db.session.add(user)
            db.session.commit()

            pwd = UserPassword(user_id=user.id, pwd_hash="some_hash")
            db.session.add(pwd)
            db.session.commit()

            assert pwd.id is not None
            assert pwd.pwd_hash == "some_hash"

    def test_password_belongs_to_user(self, app):
        with app.app_context():
            user = User(
                username="pwdrel", password_hash=b"hash", email="e@e.com"
            )
            db.session.add(user)
            db.session.commit()

            pwd = UserPassword(user_id=user.id, pwd_hash="hash")
            db.session.add(pwd)
            db.session.commit()

            assert pwd in user.password_history

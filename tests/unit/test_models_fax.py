from datetime import datetime
from avantfax.extensions import db
from avantfax.models.user import User
from avantfax.models.fax import Fax


class TestFaxModel:
    def test_create_fax(self, app):
        with app.app_context():
            fax = Fax(fax_path="/tmp/test.tiff", pages=3)
            db.session.add(fax)
            db.session.commit()
            assert fax.id is not None
            assert fax.is_inbox is True

    def test_fax_required_fax_path(self, app):
        with app.app_context():
            fax = Fax(fax_path="/tmp/required.tiff")
            db.session.add(fax)
            db.session.commit()
            assert fax.id is not None

    def test_fax_defaults(self, app):
        with app.app_context():
            fax = Fax(fax_path="/tmp/defaults.tiff")
            db.session.add(fax)
            db.session.commit()
            saved = db.session.get(Fax, fax.id)
            assert saved.is_inbox is True
            assert saved.pages is None

    def test_fax_outbox(self, app):
        with app.app_context():
            fax = Fax(fax_path="/tmp/out.tiff", is_inbox=False)
            db.session.add(fax)
            db.session.commit()
            assert fax.is_inbox is False

    def test_fax_user_relationship(self, app):
        with app.app_context():
            user = User(username="faxuser", password_hash=b"hash", email="e@e.com")
            db.session.add(user)
            db.session.commit()

            fax = Fax(fax_path="/tmp/user.tiff", user_id=user.id)
            db.session.add(fax)
            db.session.commit()

            assert fax.user_id == user.id

from datetime import datetime
from avantfax.extensions import db
from avantfax.models.distribution_list import DistributionList
from avantfax.models.user import User


class TestDistributionListModel:
    def test_create_distro_list(self, app):
        with app.app_context():
            dl = DistributionList(list_name="Team")
            db.session.add(dl)
            db.session.commit()
            assert dl.id is not None

    def test_distro_list_with_user(self, app):
        with app.app_context():
            user = User(
                username="distro_user", password_hash=b"hash", email="e@e.com"
            )
            db.session.add(user)
            db.session.commit()

            dl = DistributionList(
                list_name="Sales", last_mod_user=user.id
            )
            db.session.add(dl)
            db.session.commit()

            assert dl.last_mod_user == user.id

    def test_distro_list_with_data(self, app):
        with app.app_context():
            data = '[{"name": "Alice", "fax": "+123"}]'
            dl = DistributionList(list_name="DataList", list_data=data)
            db.session.add(dl)
            db.session.commit()

            assert dl.list_data == data

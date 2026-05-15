from avantfax.extensions import db
from avantfax.models.config import DynConf


class TestDynConfModel:
    def test_create_dynconf(self, app):
        with app.app_context():
            dc = DynConf(device="modem1", call_id="+1234567890")
            db.session.add(dc)
            db.session.commit()
            assert dc.id is not None

    def test_dynconf_defaults(self, app):
        with app.app_context():
            dc = DynConf()
            db.session.add(dc)
            db.session.commit()
            assert dc.id is not None
            assert dc.device is None
            assert dc.call_id is None

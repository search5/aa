from avantfax.extensions import db
from avantfax.models.modem import Modem


class TestModemModel:
    def test_create_modem(self, app):
        with app.app_context():
            modem = Modem(device="ttyS0")
            db.session.add(modem)
            db.session.commit()
            assert modem.id is not None

    def test_modem_optional_fields(self, app):
        with app.app_context():
            modem = Modem(
                device="ttyS1",
                alias="FAX Modem",
                contact="fax@test.com",
                printer="hp1234",
            )
            db.session.add(modem)
            db.session.commit()
            assert modem.alias == "FAX Modem"
            assert modem.contact == "fax@test.com"

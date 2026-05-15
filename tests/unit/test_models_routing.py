from avantfax.extensions import db
from avantfax.models.routing import DIDRoute, BarcodeRoute
from avantfax.models.category import FaxCategory


class TestDIDRouteModel:
    def test_create_did_route(self, app):
        with app.app_context():
            route = DIDRoute(route_code="1234")
            db.session.add(route)
            db.session.commit()
            assert route.id is not None

    def test_did_route_optional_fields(self, app):
        with app.app_context():
            route = DIDRoute(
                route_code="5678",
                alias="Main Line",
                contact="admin@test.com",
                printer="printer1",
            )
            db.session.add(route)
            db.session.commit()
            assert route.alias == "Main Line"
            assert route.contact == "admin@test.com"


class TestBarcodeRouteModel:
    def test_create_barcode_route(self, app):
        with app.app_context():
            route = BarcodeRoute(barcode="ABC123")
            db.session.add(route)
            db.session.commit()
            assert route.id is not None

    def test_barcode_route_optional_fields(self, app):
        with app.app_context():
            route = BarcodeRoute(
                barcode="XYZ789",
                alias="Barcode Alias",
                contact="barcode@test.com",
                printer="bPrinter",
            )
            db.session.add(route)
            db.session.commit()
            assert route.alias == "Barcode Alias"

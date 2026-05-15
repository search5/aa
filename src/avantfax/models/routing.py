from avantfax.extensions import db


class DIDRoute(db.Model):
    __tablename__ = "did_routes"

    id = db.Column(db.Integer, primary_key=True)
    route_code = db.Column(db.String(10), nullable=False)
    alias = db.Column(db.String(40))
    contact = db.Column(db.String(100))
    printer = db.Column(db.String(100))
    category_id = db.Column(db.Integer, db.ForeignKey("fax_categories.id"))


class BarcodeRoute(db.Model):
    __tablename__ = "barcode_routes"

    id = db.Column(db.Integer, primary_key=True)
    barcode = db.Column(db.Text)
    alias = db.Column(db.String(40))
    contact = db.Column(db.String(100))
    printer = db.Column(db.String(100))
    category_id = db.Column(db.Integer, db.ForeignKey("fax_categories.id"))

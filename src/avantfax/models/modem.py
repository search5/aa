from avantfax.extensions import db


class Modem(db.Model):
    __tablename__ = "modems"

    id = db.Column(db.Integer, primary_key=True)
    device = db.Column(db.String(10), nullable=False)
    alias = db.Column(db.String(40))
    contact = db.Column(db.String(100))
    printer = db.Column(db.String(100))
    category_id = db.Column(db.Integer, db.ForeignKey("fax_categories.id"))

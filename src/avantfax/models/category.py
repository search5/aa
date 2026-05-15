from avantfax.extensions import db


class FaxCategory(db.Model):
    __tablename__ = "fax_categories"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(30))

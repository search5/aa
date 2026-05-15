from datetime import datetime

from avantfax.extensions import db


class Fax(db.Model):
    __tablename__ = "faxes"

    id = db.Column(db.Integer, primary_key=True)
    fax_number_id = db.Column(db.Integer)
    company_id = db.Column(db.Integer, db.ForeignKey("address_book.id"))
    fax_path = db.Column(db.String(255), nullable=False)
    pages = db.Column(db.Integer)
    category_id = db.Column(db.Integer, db.ForeignKey("fax_categories.id"))
    did_route_id = db.Column(db.Integer, db.ForeignKey("did_routes.id"))
    description = db.Column(db.Text)
    last_operation = db.Column(db.DateTime)
    last_mod_user = db.Column(db.Integer, db.ForeignKey("users.id"))
    last_mod_date = db.Column(db.DateTime)
    arch_stamp = db.Column(db.DateTime)
    modem_dev = db.Column(db.String(10))
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"))
    orig_fax_num = db.Column(db.String(20))
    fax_content = db.Column(db.Text)
    is_inbox = db.Column(db.Boolean, default=True)

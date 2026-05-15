from datetime import datetime

from avantfax.extensions import db


class DistributionList(db.Model):
    __tablename__ = "distribution_lists"

    id = db.Column(db.Integer, primary_key=True)
    list_name = db.Column(db.String(255), nullable=False)
    list_data = db.Column(db.Text)
    last_mod_date = db.Column(db.DateTime, default=datetime.utcnow)
    last_mod_user = db.Column(db.Integer, db.ForeignKey("users.id"))

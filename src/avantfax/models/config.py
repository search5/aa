from avantfax.extensions import db


class DynConf(db.Model):
    __tablename__ = "dyn_conf"

    id = db.Column(db.Integer, primary_key=True)
    device = db.Column(db.String(20))
    call_id = db.Column(db.String(100))

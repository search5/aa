from datetime import datetime

from avantfax.extensions import db


class SysLog(db.Model):
    __tablename__ = "syslog"

    id = db.Column(db.Integer, primary_key=True)
    log_date = db.Column(db.DateTime, default=datetime.utcnow)
    log_text = db.Column(db.Text)

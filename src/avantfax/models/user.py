from datetime import date, datetime

from avantfax.extensions import db


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(40))
    username = db.Column(db.String(40), unique=True, nullable=False)
    password_hash = db.Column(db.LargeBinary(255), nullable=False)
    email = db.Column(db.String(99), nullable=False)
    email_sig = db.Column(db.Text)

    user_tsi = db.Column(db.String(100))
    from_company = db.Column(db.String(150))
    from_location = db.Column(db.String(150))
    from_voicenumber = db.Column(db.String(150))
    from_faxnumber = db.Column(db.String(150))
    coverpage_id = db.Column(db.Integer, nullable=True)

    fax_per_page_inbox = db.Column(db.Integer, default=15)
    fax_per_page_archive = db.Column(db.Integer, default=15)

    is_superuser = db.Column(db.Boolean, default=False)
    can_delete = db.Column(db.Boolean, default=False)
    is_admin = db.Column(db.Boolean, default=False)
    language = db.Column(db.String(5), default="en")

    modem_devs = db.Column(db.Text)
    did_routing = db.Column(db.Text)
    fax_cats = db.Column(db.Text)

    pwd_expire = db.Column(db.Date)
    pwd_cycle = db.Column(db.Integer)
    pwd_reuse = db.Column(db.Boolean, default=False)
    was_reset = db.Column(db.Boolean, default=False)
    acc_enabled = db.Column(db.Boolean, default=True)
    deleted = db.Column(db.Boolean, default=False)
    any_modem = db.Column(db.Boolean, default=False)

    last_login = db.Column(db.DateTime)
    last_ip = db.Column(db.String(45))

    password_history = db.relationship(
        "UserPassword", backref="user", lazy="dynamic", cascade="all, delete-orphan"
    )


class UserPassword(db.Model):
    __tablename__ = "user_passwords"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    pwd_hash = db.Column(db.String(255), nullable=False)

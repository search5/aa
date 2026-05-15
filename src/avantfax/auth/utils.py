import secrets
from datetime import datetime, timezone

import bcrypt

from avantfax.config import Config
from avantfax.models.user import User, UserPassword
from avantfax.extensions import db


def hash_password(password: str, work_factor: int | None = None) -> bytes:
    if work_factor is None:
        work_factor = Config.BCRYPT_WORK_FACTOR
    return bcrypt.hashpw(
        password.encode("utf-8"), bcrypt.gensalt(rounds=work_factor)
    )


def verify_password(password: str, hashed: bytes) -> bool:
    return bcrypt.checkpw(password.encode("utf-8"), hashed)


def login_user(session: dict, user: User, ip: str | None = None) -> None:
    session["user_id"] = user.id
    session["username"] = user.username
    session["is_admin"] = user.is_admin
    session["logged_in_at"] = datetime.now().timestamp()
    session["csrf_token"] = secrets.token_hex(32)
    if hasattr(session, "permanent"):
        session.permanent = True

    user.last_login = datetime.now(timezone.utc)
    if ip:
        user.last_ip = ip
    db.session.commit()


def logout_user(session: dict) -> None:
    session.pop("user_id", None)
    session.pop("username", None)
    session.pop("is_admin", None)
    session.pop("logged_in_at", None)
    session.pop("csrf_token", None)


def get_current_user(session: dict) -> User | None:
    user_id = session.get("user_id")
    if user_id is None:
        return None
    return db.session.get(User, user_id)


def is_password_expired(user: User) -> bool:
    if user.pwd_expire is None:
        return False
    from datetime import date
    return date.today() > user.pwd_expire


def check_password_reuse(user_id: int, new_password: str, session) -> bool:
    history = (
        session.query(UserPassword)
        .filter_by(user_id=user_id)
        .all()
    )
    for entry in history:
        if bcrypt.checkpw(
            new_password.encode("utf-8"), entry.pwd_hash.encode("utf-8")
        ):
            return True
    return False

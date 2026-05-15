from flask import Blueprint, request, jsonify, session, render_template, redirect

from avantfax.extensions import db
from avantfax.auth.decorators import login_required
from avantfax.auth.utils import get_current_user

bp = Blueprint("settings", __name__, url_prefix="/settings")


@bp.route("/", methods=["GET"])
@login_required
def get_settings():
    user = get_current_user(session)
    languages = [("en", "English"), ("ko", "Korean"), ("ja", "Japanese"), ("zh", "Chinese")]
    from avantfax.models.cover import CoverPage
    cover_pages = db.session.query(CoverPage).all()
    return render_template("settings/settings.html", user=user, languages=languages, cover_pages=cover_pages, message=None, error=None), 200


@bp.route("/", methods=["POST"])
@login_required
def update_settings():
    user = get_current_user(session)
    data = request.get_json(silent=True) or request.form

    if "name" in data:
        user.name = data["name"]
    if "language" in data:
        user.language = data["language"]
    if "email_sig" in data:
        user.email_sig = data["email_sig"]
    if "from_company" in data:
        user.from_company = data["from_company"]
    if "from_location" in data:
        user.from_location = data["from_location"]
    if "from_voicenumber" in data:
        user.from_voicenumber = data["from_voicenumber"]
    if "from_faxnumber" in data:
        user.from_faxnumber = data["from_faxnumber"]
    if "fax_per_page_inbox" in data:
        user.fax_per_page_inbox = int(data["fax_per_page_inbox"])
    if "fax_per_page_archive" in data:
        user.fax_per_page_archive = int(data["fax_per_page_archive"])
    if "coverpage_id" in data and data["coverpage_id"]:
        try:
            user.coverpage_id = int(data["coverpage_id"])
        except (ValueError, TypeError):
            pass

    error = None
    opass = data.get("opass", "")
    npass = data.get("npass", "")
    vpass = data.get("vpass", "")
    if opass and npass:
        from avantfax.auth.utils import verify_password, hash_password, check_password_reuse
        from avantfax.models.user import UserPassword
        if not verify_password(opass, user.password_hash):
            error = "Current password is incorrect"
        elif npass != vpass:
            error = "New passwords do not match"
        elif len(npass) < 8:
            error = "Password must be at least 8 characters"
        elif check_password_reuse(user.id, npass, db.session):
            error = "Password has been used before"
        else:
            old_hash = user.password_hash.decode("utf-8")
            user.password_hash = hash_password(npass)
            db.session.add(UserPassword(user_id=user.id, pwd_hash=old_hash))

    db.session.commit()

    if request.is_json:
        return jsonify({"message": "Settings updated", "user": user_to_dict(user)}), 200
    languages = [("en", "English"), ("ko", "Korean"), ("ja", "Japanese"), ("zh", "Chinese")]
    from avantfax.models.cover import CoverPage
    cover_pages = db.session.query(CoverPage).all()
    if error:
        return render_template("settings/settings.html", user=user, languages=languages, cover_pages=cover_pages, message=None, error=error), 400
    return render_template("settings/settings.html", user=user, languages=languages, cover_pages=cover_pages, message="Settings updated", error=None), 200


def user_to_dict(user):
    return {
        "id": user.id,
        "username": user.username,
        "name": user.name,
        "email": user.email,
        "language": user.language,
        "email_sig": user.email_sig,
        "from_company": user.from_company,
        "from_location": user.from_location,
        "from_voicenumber": user.from_voicenumber,
        "from_faxnumber": user.from_faxnumber,
        "fax_per_page_inbox": user.fax_per_page_inbox,
        "fax_per_page_archive": user.fax_per_page_archive,
        "is_admin": user.is_admin,
    }

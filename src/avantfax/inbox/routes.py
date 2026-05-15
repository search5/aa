from flask import Blueprint, request, jsonify, session, render_template, redirect

from avantfax.extensions import db
from avantfax.models.fax import Fax
from avantfax.models.modem import Modem
from avantfax.auth.decorators import login_required
from avantfax.auth.utils import get_current_user

bp = Blueprint("inbox", __name__, url_prefix="/inbox")


@bp.route("/")
@login_required
def list_inbox():
    page = request.args.get("page", 1, type=int)
    per_page = request.args.get("per_page", 15, type=int)

    query = db.session.query(Fax).filter_by(is_inbox=True).order_by(Fax.id.desc())
    total = query.count()
    faxes = query.offset((page - 1) * per_page).limit(per_page).all()
    pages = (total + per_page - 1) // per_page if total > 0 else 1
    modems = db.session.query(Modem).all()
    user = get_current_user(session)
    inbox_count = total

    return render_template("inbox/inbox.html", faxes=[fax_to_dict(f) for f in faxes],
                           modems=[{"alias": m.alias, "device": m.device, "status": "Unknown", "class": "unknown"} for m in modems],
                           page=page, per_page=per_page, pages=pages, total=total, user=user, inbox_count=inbox_count), 200


@bp.route("/<int:fax_id>/assign", methods=["POST"])
@login_required
def assign_fax(fax_id):
    data = request.get_json(silent=True) or request.form
    user_id = int(data.get("user_id", 0))
    fax = db.session.get(Fax, fax_id)
    if fax is None:
        return jsonify({"error": "Fax not found"}), 404
    fax.user_id = user_id
    db.session.commit()
    if request.is_json:
        return jsonify({"message": "Fax assigned", "user_id": fax.user_id}), 200
    return redirect("/inbox/")


@bp.route("/<int:fax_id>/note", methods=["POST"])
@login_required
def set_note(fax_id):
    data = request.get_json(silent=True) or request.form
    description = data.get("description", "")
    fax = db.session.get(Fax, fax_id)
    if fax is None:
        return jsonify({"error": "Fax not found"}), 404
    fax.description = description
    db.session.commit()
    if request.is_json:
        return jsonify({"message": "Note updated", "description": fax.description}), 200
    return redirect("/inbox/")


@bp.route("/<int:fax_id>", methods=["DELETE"])
@login_required
def delete_fax(fax_id):
    fax = db.session.get(Fax, fax_id)
    if fax is None:
        return jsonify({"error": "Fax not found"}), 404
    db.session.delete(fax)
    db.session.commit()
    return jsonify({"message": "Fax deleted"}), 200


@bp.route("/<int:fax_id>/delete", methods=["POST"])
@login_required
def delete_fax_post(fax_id):
    fax = db.session.get(Fax, fax_id)
    if fax is None:
        return jsonify({"error": "Fax not found"}), 404
    db.session.delete(fax)
    db.session.commit()
    return redirect("/inbox/")


@bp.route("/<int:fax_id>/archive", methods=["POST"])
@login_required
def archive_fax(fax_id):
    fax = db.session.get(Fax, fax_id)
    if fax is None:
        return jsonify({"error": "Fax not found"}), 404
    fax.is_inbox = False
    db.session.commit()
    if request.is_json:
        return jsonify({"message": "Fax archived", "is_inbox": fax.is_inbox}), 200
    return redirect("/inbox/")


def fax_to_dict(fax):
    return {
        "id": fax.id,
        "fax_path": fax.fax_path,
        "pages": fax.pages,
        "user_id": fax.user_id,
        "is_inbox": fax.is_inbox,
        "description": fax.description,
        "modem_dev": fax.modem_dev,
        "orig_fax_num": fax.orig_fax_num,
        "company": getattr(fax, "company", None),
        "date": getattr(fax, "date", ""),
        "status": getattr(fax, "status", ""),
    }

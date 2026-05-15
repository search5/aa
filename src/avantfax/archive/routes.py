from flask import Blueprint, request, jsonify, render_template, session

from avantfax.extensions import db
from avantfax.models.fax import Fax
from avantfax.auth.decorators import login_required
from avantfax.auth.utils import get_current_user
from avantfax.inbox.routes import fax_to_dict

bp = Blueprint("archive", __name__, url_prefix="/archive")


@bp.route("/")
@login_required
def list_archive():
    page = request.args.get("page", 1, type=int)
    per_page = request.args.get("per_page", 15, type=int)
    type_filter = request.args.get("type")

    query = db.session.query(Fax).order_by(Fax.id.desc())

    if type_filter == "inbox":
        query = query.filter_by(is_inbox=True)
    elif type_filter == "outbox":
        query = query.filter_by(is_inbox=False)

    total = query.count()
    faxes = query.offset((page - 1) * per_page).limit(per_page).all()
    pages = (total + per_page - 1) // per_page if total > 0 else 1
    user = get_current_user(session)

    return render_template("archive/archive.html", faxes=[fax_to_dict(f) for f in faxes],
                           total=total, page=page, per_page=per_page, pages=pages,
                           type=type_filter, kw="", user=user), 200

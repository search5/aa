import os
import tempfile
from datetime import datetime

from flask import Blueprint, request, jsonify, session, render_template, redirect

from avantfax.extensions import db
from avantfax.models.fax import Fax
from avantfax.models.cover import CoverPage
from avantfax.auth.decorators import login_required
from avantfax.auth.utils import get_current_user
from avantfax.sendfax.hylafax import sendfax_command, is_allowed_file
from avantfax.cli.faxcover import replace_placeholders

bp = Blueprint("sendfax", __name__, url_prefix="/sendfax")


@bp.route("/refax/<int:fax_id>", methods=["GET"])
@login_required
def refax_page(fax_id):
    from avantfax.auth.utils import get_current_user
    fax = db.session.get(Fax, fax_id)
    if fax is None:
        return jsonify({"error": "Fax not found"}), 404
    user = get_current_user(session)
    cover_pages = db.session.query(CoverPage).all()
    return render_template("sendfax/refax.html", fax=fax, user=user, cover_pages=cover_pages, message=None, error=None), 200


@bp.route("/refax/<int:fax_id>", methods=["POST"])
@login_required
def refax_submit(fax_id):
    fax = db.session.get(Fax, fax_id)
    if fax is None:
        return jsonify({"error": "Fax not found"}), 404
    destination = request.form.get("destination", "").strip()
    if not destination:
        return jsonify({"error": "Destination number is required"}), 400
    user = get_current_user(session)
    cover_pages = db.session.query(CoverPage).all()
    return render_template("sendfax/refax.html", fax=fax, user=user, cover_pages=cover_pages, message="Fax queued for resend", error=None), 200


@bp.route("/", methods=["GET"])
@login_required
def send_fax_page():
    user = get_current_user(session)
    cover_pages = db.session.query(CoverPage).all()
    return render_template("sendfax/sendfax.html", user=user, cover_pages=cover_pages, message=None, error=None, job_id=None), 200


@bp.route("/", methods=["POST"])
@login_required
def submit_fax():
    destination = (request.form.get("destination") or
                   (request.get_json(silent=True) or {}).get("destination", "")).strip()
    user = get_current_user(session)
    cover_pages = db.session.query(CoverPage).all()

    error = None
    if not destination:
        error = "Destination number is required"
    elif "file" not in request.files:
        error = "No file provided"
    else:
        file = request.files["file"]
        if file.filename == "":
            error = "No file selected"
        elif not is_allowed_file(file.filename):
            error = "Invalid file format. Allowed: PDF, TIFF, PS"

    if error:
        if request.is_json:
            return jsonify({"error": error}), 400
        return render_template("sendfax/sendfax.html", user=user, cover_pages=cover_pages, error=error, message=None, job_id=None), 400

    try:
        cover_id = int(request.form.get("cover_id", 0))
    except (ValueError, TypeError):
        cover_id = 0

    with tempfile.NamedTemporaryFile(
        delete=False, suffix=os.path.splitext(file.filename)[1]
    ) as tmp:
        file.save(tmp.name)
        tmp_path = tmp.name

    if cover_id:
        cover = db.session.get(CoverPage, cover_id)
        if cover:
            user_cover = get_current_user(session)
            replace_placeholders("",
                from_name=getattr(user_cover, "name", "") or "",
                from_company=getattr(user_cover, "from_company", "") or "",
                from_fax_number=getattr(user_cover, "from_faxnumber", "") or "",
                to_company=destination,
            )

    try:
        returncode, stdout, stderr = sendfax_command(tmp_path, destination, cover_id=cover_id)
        if returncode != 0:
            if request.is_json:
                return jsonify({"error": "Failed to send fax", "details": stderr}), 500
            return render_template("sendfax/sendfax.html", user=user, cover_pages=cover_pages, error=f"Failed: {stderr}", message=None, job_id=None), 500
        if request.is_json:
            return jsonify({"message": "Fax queued successfully", "destination": destination, "result": stdout.strip()}), 200
        return render_template("sendfax/sendfax.html", user=user, cover_pages=cover_pages, message=f"Fax queued successfully to {destination}", error=None, job_id=stdout.strip()), 200
    finally:
        try:
            os.unlink(tmp_path)
        except OSError:
            pass

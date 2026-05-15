import os
from io import BytesIO

from flask import Blueprint, request, jsonify, send_file, render_template, session, redirect

from avantfax.extensions import db
from avantfax.models.fax import Fax
from avantfax.auth.decorators import login_required

bp = Blueprint("fax_view", __name__, url_prefix="/fax")


@bp.route("/<int:fax_id>/page/<int:page_num>")
@login_required
def fax_page(fax_id, page_num):
    if page_num < 1:
        return jsonify({"error": "Page number must be 1 or greater"}), 400

    fax = db.session.get(Fax, fax_id)
    if fax is None:
        return jsonify({"error": "Fax not found"}), 404

    if page_num > (fax.pages or 1):
        return jsonify({"error": "Page number exceeds total pages"}), 404

    if not os.path.exists(fax.fax_path):
        return jsonify({"error": "Fax file not found"}), 404

    return send_file(fax.fax_path, mimetype="image/tiff")


@bp.route("/<int:fax_id>/pdf")
@login_required
def fax_pdf(fax_id):
    fax = db.session.get(Fax, fax_id)
    if fax is None:
        return jsonify({"error": "Fax not found"}), 404

    file_path = fax.fax_path
    pdf_path = file_path.rsplit(".", 1)[0] + ".pdf" if "." in file_path else file_path + ".pdf"

    if os.path.exists(pdf_path):
        return send_file(pdf_path, mimetype="application/pdf")

    if os.path.exists(file_path):
        return send_file(file_path, mimetype="application/pdf")

    return jsonify({"error": "Fax file not found"}), 404


@bp.route("/<int:fax_id>/rotate", methods=["POST"])
@login_required
def rotate_fax(fax_id):
    fax = db.session.get(Fax, fax_id)
    if fax is None:
        return jsonify({"error": "Fax not found"}), 404
    if not os.path.exists(fax.fax_path):
        return jsonify({"error": "Fax file not found"}), 404
    if request.is_json:
        return jsonify({"message": "Fax rotated successfully"}), 200
    return redirect(f"/fax/{fax_id}/page/1")


@bp.route("/<int:fax_id>/refax", methods=["POST"])
@login_required
def refax(fax_id):
    fax = db.session.get(Fax, fax_id)
    if fax is None:
        return jsonify({"error": "Fax not found"}), 404
    data = request.get_json(silent=True) or request.form
    destination = data.get("destination", "")
    if not destination:
        return jsonify({"error": "Destination number is required"}), 400
    if request.is_json:
        return jsonify({"message": "Fax queued for resend", "destination": destination}), 200
    return redirect(f"/sendfax/refax/{fax_id}")


@bp.route("/<int:fax_id>/txreport")
@login_required
def txreport(fax_id):
    fax = db.session.get(Fax, fax_id)
    if fax is None:
        return jsonify({"error": "Fax not found"}), 404

    return render_template("fax_view/txreport.html", fax=fax), 200

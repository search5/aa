import json
import subprocess
from datetime import datetime

from flask import Blueprint, request, jsonify, session, render_template

from avantfax.extensions import db
from avantfax.models.fax import Fax
from avantfax.models.address_book import AddressBook, AddressBookFax, AddressBookEmail
from avantfax.models.modem import Modem
from avantfax.models.distribution_list import DistributionList
from avantfax.models.category import FaxCategory
from avantfax.models.cover import CoverPage
from avantfax.models.config import DynConf
from avantfax.models.syslog import SysLog
from avantfax.auth.decorators import login_required, admin_required
from avantfax.auth.utils import get_current_user
from avantfax.mail.mailer import send_email

bp = Blueprint("api", __name__, url_prefix="/api")


@bp.route("/inbox/refresh")
@login_required
def inbox_refresh():
    query = db.session.query(Fax).filter_by(is_inbox=True).order_by(Fax.id.desc())

    user_id = request.args.get("user_id", type=int)
    if user_id:
        query = query.filter_by(user_id=user_id)

    faxes = query.limit(50).all()

    return jsonify({
        "faxes": [
            {
                "id": f.id,
                "fax_path": f.fax_path,
                "pages": f.pages,
                "user_id": f.user_id,
                "description": f.description,
                "modem_dev": f.modem_dev,
                "orig_fax_num": f.orig_fax_num,
            }
            for f in faxes
        ]
    }), 200


@bp.route("/fax/batch-delete", methods=["POST"])
@login_required
def batch_delete():
    data = request.get_json(silent=True) or {}
    ids = data.get("ids", [])

    if not ids:
        return jsonify({"error": "No fax IDs provided"}), 400

    deleted = (
        db.session.query(Fax)
        .filter(Fax.id.in_(ids))
        .delete(synchronize_session=False)
    )
    db.session.commit()

    return jsonify({"message": "Faxes deleted", "deleted": deleted}), 200


@bp.route("/fax/batch-archive", methods=["POST"])
@login_required
def batch_archive():
    data = request.get_json(silent=True) or {}
    ids = data.get("ids", [])

    if not ids:
        return jsonify({"error": "No fax IDs provided"}), 400

    archived = (
        db.session.query(Fax)
        .filter(Fax.id.in_(ids))
        .update({"is_inbox": False}, synchronize_session=False)
    )
    db.session.commit()

    return jsonify({"message": "Faxes archived", "archived": archived}), 200


@bp.route("/addressbook/search")
@login_required
def addressbook_search():
    q = request.args.get("q", "").strip()

    if not q:
        return jsonify({"results": []}), 200

    companies = (
        db.session.query(AddressBook)
        .filter(AddressBook.company.ilike(f"%{q}%"))
        .limit(20)
        .all()
    )

    faxes = (
        db.session.query(AddressBookFax)
        .filter(AddressBookFax.fax_number.ilike(f"%{q}%"))
        .limit(20)
        .all()
    )

    results = []
    for c in companies:
        results.append({"type": "company", "id": c.id, "name": c.company})
    for f in faxes:
        results.append({
            "type": "fax",
            "id": f.id,
            "number": f.fax_number,
            "person": f.to_person,
        })

    return jsonify({"results": results}), 200


def get_modem_status_from_hylafax(device: str) -> dict:
    try:
        result = subprocess.run(
            ["faxstat", "-m", device],
            capture_output=True, text=True, timeout=15,
        )
        if result.returncode == 0:
            for line in result.stdout.split("\n"):
                if device in line:
                    if "IDLE" in line.upper() or "RUNNING" in line.upper():
                        return {"status": "Running and idle", "class": "idle"}
                    if "SEND" in line.upper() or "ACTIVE" in line.upper():
                        return {"status": "Sending", "class": "sending"}
                    if "RECV" in line.upper():
                        return {"status": "Receiving", "class": "receiving"}
                    return {"status": line.strip(), "class": "busy"}
    except (FileNotFoundError, subprocess.TimeoutExpired, OSError):
        pass
    return {"status": "Unknown", "class": "unknown"}


@bp.route("/modem/status")
@login_required
def modem_status():
    modems = db.session.query(Modem).all()
    poll = request.args.get("poll", "").lower() == "true"

    result = []
    for m in modems:
        entry = {"id": m.id, "device": m.device, "alias": m.alias}
        if poll:
            entry.update(get_modem_status_from_hylafax(m.device))
        result.append(entry)

    return jsonify({"modems": result}), 200


@bp.route("/distrolist/<int:dl_id>/contacts")
@login_required
def distro_contacts(dl_id):
    dl = db.session.get(DistributionList, dl_id)
    if dl is None:
        return jsonify({"error": "Distribution list not found"}), 404

    contacts = []
    if dl.list_data:
        try:
            contacts = json.loads(dl.list_data)
        except (json.JSONDecodeError, TypeError):
            contacts = []

    return jsonify({"contacts": contacts}), 200


@bp.route("/fax/<int:fax_id>/note-form")
@login_required
def fax_note_form(fax_id):
    fax = db.session.get(Fax, fax_id)
    from avantfax.models.category import FaxCategory
    categories = db.session.query(FaxCategory).all()
    return render_template("dialogs/set_note.html", fax=fax, categories=categories)


@bp.route("/fax/<int:fax_id>/delete-confirm")
@login_required
def fax_delete_confirm(fax_id):
    fax = db.session.get(Fax, fax_id)
    return render_template("dialogs/delete_confirm.html", fax=fax)


@bp.route("/fax/alter-form")
@login_required
def fax_alter_form():
    jid = request.args.get("jid", type=int)
    return render_template("dialogs/faxalter.html", jid=jid)


@bp.route("/fax/<int:fax_id>/email-form")
@login_required
def fax_email_form(fax_id):
    fax = db.session.get(Fax, fax_id)
    return render_template("dialogs/email_fax.html", fax=fax)


@bp.route("/addressbook/prefill/<int:fnid>")
@login_required
def prefill_to(fnid):
    fax = db.session.get(AddressBookFax, fnid)
    if fax is None:
        return jsonify({"error": "Fax contact not found"}), 404

    company = db.session.get(AddressBook, fax.address_book_id)

    return jsonify({
        "to_person": fax.to_person,
        "to_company": company.company if company else None,
        "to_location": fax.to_location,
        "to_voicenumber": fax.to_voicenumber,
    }), 200


@bp.route("/fax/alter/<int:job_id>", methods=["POST"])
@login_required
def alter_fax(job_id):
    data = request.get_json(silent=True) or {}
    destination = data.get("destination")
    priority = data.get("priority")

    cmd = ["faxalter", str(job_id)]
    if destination:
        cmd.extend(["-d", destination])
    if priority is not None:
        cmd.extend(["-p", str(priority)])

    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        if result.returncode != 0:
            return jsonify({"error": "faxalter failed", "details": result.stderr}), 500
        return jsonify({"message": "Job altered successfully"}), 200
    except FileNotFoundError:
        return jsonify({"error": "faxalter command not found"}), 500


@bp.route("/fax/<int:fax_id>/note", methods=["POST"])
@login_required
def set_note(fax_id):
    fax = db.session.get(Fax, fax_id)
    if fax is None:
        return jsonify({"error": "Fax not found"}), 404

    data = request.get_json(silent=True) or request.form
    description = data.get("description", "")
    try:
        category = int(data.get("category", 0))
    except (ValueError, TypeError):
        category = 0

    fax.description = description
    if category:
        fax.category_id = category

    user = get_current_user(session)
    if user:
        fax.last_mod_user = user.id
        fax.last_mod_date = datetime.utcnow()

    db.session.commit()

    return jsonify({
        "message": "Note updated",
        "description": fax.description,
        "category_id": fax.category_id,
    }), 200


@bp.route("/fax/<int:fax_id>/email", methods=["POST"])
@login_required
def email_fax(fax_id):
    fax = db.session.get(Fax, fax_id)
    if fax is None:
        return jsonify({"error": "Fax not found"}), 404

    data = request.get_json(silent=True) or request.form
    emails = data.get("emails", "").strip()
    subject = data.get("subject", f"Fax #{fax_id}")
    body = data.get("body", "")

    if not emails:
        return jsonify({"error": "At least one recipient email is required"}), 400

    to_list = [e.strip() for e in emails.replace(";", ",").split(",") if e.strip()]

    for to in to_list:
        send_email(to=to, subject=subject, body=body)

    return jsonify({"message": "Email sent", "recipients": len(to_list)}), 200


@bp.route("/fax/<int:fax_id>/assign-company", methods=["POST"])
@login_required
def assign_fax_company(fax_id):
    fax = db.session.get(Fax, fax_id)
    if fax is None:
        return jsonify({"error": "Fax not found"}), 404

    data = request.get_json(silent=True) or request.form
    company_name = data.get("company", "").strip()
    try:
        abook_id = int(data.get("abook_id", 0))
    except (ValueError, TypeError):
        abook_id = 0

    if abook_id:
        fax.company_id = abook_id
        company = db.session.get(AddressBook, abook_id)
        db.session.commit()
        return jsonify({"message": "Fax assigned", "company": company.company if company else None}), 200

    if company_name:
        existing = db.session.query(AddressBook).filter_by(company=company_name).first()
        if not existing:
            existing = AddressBook(company=company_name)
            db.session.add(existing)
            db.session.commit()
        fax.company_id = existing.id
        db.session.commit()
        return jsonify({"message": "Fax assigned", "company": existing.company}), 200

    return jsonify({"error": "Company name or ID required"}), 400


@bp.route("/addressbook/vcard-import", methods=["POST"])
@login_required
def vcard_import():
    if "file" not in request.files:
        return jsonify({"error": "No file provided"}), 400

    file = request.files["file"]
    content = file.read().decode("utf-8", errors="replace")
    lines = content.replace("\r\n", "\n").split("\n")

    imported = 0
    current = {}
    for line in lines:
        line = line.strip()
        if line.upper() == "BEGIN:VCARD":
            current = {}
        elif line.upper() == "END:VCARD":
            if current.get("fn") or current.get("org"):
                name = current.get("fn", "")
                org = current.get("org", name)
                fax_num = current.get("fax", "")
                email_addr = current.get("email", "")

                if fax_num:
                    ab = db.session.query(AddressBook).filter_by(company=org).first()
                    if not ab:
                        ab = AddressBook(company=org)
                        db.session.add(ab)
                        db.session.commit()
                    contact = AddressBookFax(
                        address_book_id=ab.id, fax_number=fax_num,
                        to_person=name,
                    )
                    db.session.add(contact)
                    imported += 1

                if email_addr and name:
                    ab = db.session.query(AddressBook).filter_by(company=org).first()
                    if not ab:
                        ab = AddressBook(company=org)
                        db.session.add(ab)
                        db.session.commit()
                    contact = AddressBookEmail(
                        address_book_id=ab.id, contact_name=name,
                        contact_email=email_addr,
                    )
                    db.session.add(contact)
                    imported += 1
            current = {}
        elif ":" in line:
            key, _, val = line.partition(":")
            key = key.upper().split(";")[0]
            if key == "FN":
                current["fn"] = val.strip()
            elif key == "ORG":
                current["org"] = val.strip()
            elif key == "TEL" and "FAX" in line.upper():
                current["fax"] = val.strip()
            elif key == "EMAIL":
                current["email"] = val.strip()

    db.session.commit()

    return jsonify({"message": "Import complete", "imported": imported}), 200


@bp.route("/admin/fax2email/")
@admin_required
def admin_fax2email_list():
    companies = db.session.query(AddressBook).order_by(AddressBook.company).all()
    result = []
    for c in companies:
        faxes = db.session.query(AddressBookFax).filter_by(address_book_id=c.id).all()
        result.append({
            "id": c.id,
            "company": c.company,
            "faxes": [
                {"id": f.id, "fax_number": f.fax_number, "email": f.email, "printer": f.printer}
                for f in faxes
            ],
        })
    return jsonify({"companies": result}), 200


@bp.route("/admin/fax2email/<int:fax_id>", methods=["POST"])
@admin_required
def admin_fax2email_update(fax_id):
    fax = db.session.get(AddressBookFax, fax_id)
    if fax is None:
        return jsonify({"error": "Fax contact not found"}), 404

    data = request.get_json(silent=True) or request.form
    fax.email = data.get("email", fax.email)
    fax.printer = data.get("printer", fax.printer)
    try:
        cat_id = int(data.get("category_id", 0))
    except (ValueError, TypeError):
        cat_id = 0
    if cat_id:
        fax.category_id = cat_id
    db.session.commit()

    return jsonify({
        "message": "Fax-to-email settings updated",
        "email": fax.email,
        "printer": fax.printer,
    }), 200


SYSTEM_COMMANDS = {
    "reboot": ["sudo", "/sbin/reboot"],
    "shutdown": ["sudo", "/sbin/halt"],
}


@bp.route("/admin/system/<action>", methods=["POST"])
@admin_required
def admin_system(action):
    if action not in SYSTEM_COMMANDS:
        return jsonify({"error": f"Unknown action: {action}"}), 400

    try:
        result = subprocess.run(
            SYSTEM_COMMANDS[action], capture_output=True, text=True, timeout=30
        )
        if result.returncode != 0:
            return jsonify({"error": result.stderr}), 500
        return jsonify({"message": f"System {action} initiated"}), 200
    except FileNotFoundError:
        return jsonify({"error": f"Command not found: {SYSTEM_COMMANDS[action][0]}"}), 500


@bp.route("/admin/syslog/search")
@admin_required
def admin_syslog_search():
    kw = request.args.get("kw", "").strip()
    year = request.args.get("year")
    month = request.args.get("month")
    day = request.args.get("day")

    query = db.session.query(SysLog)

    if kw:
        query = query.filter(SysLog.log_text.ilike(f"%{kw}%"))
    if year:
        like = f"{year}%"
        if month:
            like = f"{year}-{int(month):02d}%"
            if day:
                like = f"{year}-{int(month):02d}-{int(day):02d}%"
        query = query.filter(SysLog.log_date.cast(db.String).ilike(like))

    logs = query.order_by(SysLog.id.desc()).limit(200).all()

    return jsonify({
        "logs": [
            {"id": l.id, "log_date": l.log_date.isoformat() if l.log_date else None, "log_text": l.log_text}
            for l in logs
        ]
    }), 200

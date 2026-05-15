from flask import Blueprint, request, jsonify, render_template, session, redirect

from avantfax.extensions import db
from avantfax.models.address_book import AddressBook, AddressBookFax, AddressBookEmail
from avantfax.models.distribution_list import DistributionList
from avantfax.auth.decorators import login_required

bp = Blueprint("addressbook", __name__, url_prefix="/addressbook")


@bp.route("/")
@login_required
def list_addressbooks():
    from avantfax.auth.utils import get_current_user
    companies = db.session.query(AddressBook).order_by(AddressBook.company).all()
    user = get_current_user(session)
    selected_id = request.args.get("abook_id", type=int)
    return render_template("addressbook/list.html", companies=companies, user=user, selected_id=selected_id, inbox_count=0), 200


@bp.route("/blank")
@login_required
def addressbook_blank():
    return render_template("addressbook/blank.html"), 200


@bp.route("/<int:ab_id>/edit")
@login_required
def addressbook_edit_iframe(ab_id):
    from avantfax.auth.utils import get_current_user
    ab = db.session.get(AddressBook, ab_id)
    if ab is None:
        return '<body style="margin:2em;color:red;">Company not found</body>', 404
    faxes = db.session.query(AddressBookFax).filter_by(address_book_id=ab_id).all()
    from avantfax.models.category import FaxCategory
    categories = db.session.query(FaxCategory).all()
    user = get_current_user(session)
    return render_template("addressbook/edit.html", company=ab, faxes=faxes, categories=categories, user=user, create=False, message=None, error=None, superuser=user.is_admin if user else False), 200


@bp.route("/emailbook/")
@login_required
def list_emailbook():
    from avantfax.auth.utils import get_current_user
    contacts = db.session.query(AddressBookEmail).order_by(AddressBookEmail.contact_name).all()
    user = get_current_user(session)
    return render_template("addressbook/emailbook.html", contacts=contacts, user=user), 200


@bp.route("/", methods=["POST"])
@login_required
def create_addressbook():
    data = request.get_json(silent=True) or request.form
    company = data.get("company", "").strip()

    if not company:
        return jsonify({"error": "Company name is required"}), 400

    existing = db.session.query(AddressBook).filter_by(company=company).first()
    if existing:
        return jsonify({"error": "Company already exists"}), 409

    ab = AddressBook(company=company)
    db.session.add(ab)
    db.session.commit()

    if request.is_json:
        return jsonify({"id": ab.id, "company": ab.company}), 201
    return redirect(f"/addressbook/{ab.id}")


@bp.route("/<int:ab_id>", methods=["GET"])
@login_required
def edit_addressbook(ab_id):
    from avantfax.auth.utils import get_current_user
    ab = db.session.get(AddressBook, ab_id)
    if ab is None:
        return jsonify({"error": "Address book not found"}), 404
    faxes = db.session.query(AddressBookFax).filter_by(address_book_id=ab_id).all()
    user = get_current_user(session)
    from avantfax.models.category import FaxCategory
    categories = db.session.query(FaxCategory).all()
    return render_template("addressbook/edit.html", company=ab, faxes=faxes, categories=categories, user=user, create=False, message=None, error=None, superuser=user.is_admin if user else False), 200


@bp.route("/<int:ab_id>", methods=["POST"])
@login_required
def update_addressbook(ab_id):
    ab = db.session.get(AddressBook, ab_id)
    if ab is None:
        return jsonify({"error": "Address book not found"}), 404
    data = request.form
    company_name = data.get("company", "").strip()
    if company_name:
        ab.company = company_name

    new_faxnum = data.get("new_faxnum", "").strip()
    if new_faxnum:
        from avantfax.models.address_book import AddressBookFax
        fax = AddressBookFax(
            address_book_id=ab_id, fax_number=new_faxnum,
            to_person=data.get("new_to_person"),
            to_location=data.get("new_to_location"),
            to_voicenumber=data.get("new_to_voicenumber"),
            description=data.get("new_desc"),
        )
        db.session.add(fax)

    fax_numbers = data.getlist("faxnumber[]") if hasattr(data, "getlist") else []
    abookfax_ids = data.getlist("abookfax_id[]") if hasattr(data, "getlist") else []
    to_persons = data.getlist("to_person[]") if hasattr(data, "getlist") else []
    to_locations = data.getlist("to_location[]") if hasattr(data, "getlist") else []
    to_voices = data.getlist("to_voicenumber[]") if hasattr(data, "getlist") else []
    descriptions = data.getlist("description[]") if hasattr(data, "getlist") else []

    for i, fax_id in enumerate(abookfax_ids):
        fax_id = fax_id.strip()
        if not fax_id:
            continue
        try:
            existing = db.session.get(AddressBookFax, int(fax_id))
            if existing:
                if i < len(fax_numbers) and fax_numbers[i].strip():
                    existing.fax_number = fax_numbers[i].strip()
                if i < len(to_persons):
                    existing.to_person = to_persons[i].strip() or None
                if i < len(to_locations):
                    existing.to_location = to_locations[i].strip() or None
                if i < len(to_voices):
                    existing.to_voicenumber = to_voices[i].strip() or None
                if i < len(descriptions):
                    existing.description = descriptions[i].strip() or None
        except (ValueError, TypeError):
            pass

    db.session.commit()

    if request.is_json:
        return jsonify({"id": ab.id, "company": ab.company}), 200
    return render_template("addressbook/edit.html", company=ab,
        faxes=db.session.query(AddressBookFax).filter_by(address_book_id=ab_id).all(),
        categories=db.session.query(FaxCategory).all(),
        user=get_current_user(session), create=False,
        message="Company updated successfully", error=None,
        superuser=get_current_user(session).is_admin if get_current_user(session) else False), 200


@bp.route("/<int:ab_id>/delete", methods=["POST"])
@login_required
def delete_addressbook_post(ab_id):
    ab = db.session.get(AddressBook, ab_id)
    if ab is None:
        return jsonify({"error": "Address book not found"}), 404
    db.session.delete(ab)
    db.session.commit()
    return redirect("/addressbook/")


@bp.route("/<int:ab_id>", methods=["DELETE"])
@login_required
def delete_addressbook(ab_id):
    ab = db.session.get(AddressBook, ab_id)
    if ab is None:
        return jsonify({"error": "Address book not found"}), 404
    db.session.delete(ab)
    db.session.commit()
    return jsonify({"message": "Address book deleted"}), 200


@bp.route("/<int:ab_id>/faxes")
@login_required
def list_faxes(ab_id):
    faxes = db.session.query(AddressBookFax).filter_by(
        address_book_id=ab_id
    ).all()
    return jsonify({
        "faxes": [
            {
                "id": f.id,
                "fax_number": f.fax_number,
                "email": f.email,
                "description": f.description,
                "to_person": f.to_person,
            }
            for f in faxes
        ]
    }), 200


@bp.route("/<int:ab_id>/faxes", methods=["POST"])
@login_required
def create_fax(ab_id):
    data = request.get_json(silent=True) or request.form
    fax_number = data.get("fax_number", "").strip()
    if not fax_number:
        return jsonify({"error": "Fax number is required"}), 400
    ab = db.session.get(AddressBook, ab_id)
    if ab is None:
        return jsonify({"error": "Address book not found"}), 404
    fax = AddressBookFax(
        address_book_id=ab_id, fax_number=fax_number,
        email=data.get("email"), description=data.get("description"),
        to_person=data.get("to_person"), to_location=data.get("to_location"),
        to_voicenumber=data.get("to_voicenumber"),
    )
    db.session.add(fax)
    db.session.commit()
    if request.is_json:
        return jsonify({"id": fax.id, "fax_number": fax.fax_number}), 201
    return redirect(f"/addressbook/{ab_id}")


@bp.route("/faxes/<int:fax_id>/delete", methods=["POST"])
@login_required
def delete_fax_post(fax_id):
    fax = db.session.get(AddressBookFax, fax_id)
    if fax is None:
        return jsonify({"error": "Fax contact not found"}), 404
    from flask import request as flask_req
    ab_id = fax.address_book_id
    db.session.delete(fax)
    db.session.commit()
    return redirect(f"/addressbook/{ab_id}")


@bp.route("/faxes/<int:fax_id>", methods=["DELETE"])
@login_required
def delete_fax(fax_id):
    fax = db.session.get(AddressBookFax, fax_id)
    if fax is None:
        return jsonify({"error": "Fax contact not found"}), 404
    db.session.delete(fax)
    db.session.commit()
    return jsonify({"message": "Fax contact deleted"}), 200


@bp.route("/<int:ab_id>/emails", methods=["POST"])
@login_required
def create_email(ab_id):
    data = request.get_json(silent=True) or request.form
    contact_email = data.get("contact_email", "").strip()
    if not contact_email:
        return jsonify({"error": "Email address is required"}), 400
    ab = db.session.get(AddressBook, ab_id)
    if ab is None:
        return jsonify({"error": "Address book not found"}), 404
    email = AddressBookEmail(
        address_book_id=ab_id, contact_name=data.get("contact_name"), contact_email=contact_email,
    )
    db.session.add(email)
    db.session.commit()
    if request.is_json:
        return jsonify({"id": email.id, "contact_email": email.contact_email}), 201
    return redirect(f"/addressbook/{ab_id}")


@bp.route("/emails/<int:email_id>", methods=["DELETE"])
@login_required
def delete_email(email_id):
    email = db.session.get(AddressBookEmail, email_id)
    if email is None:
        return jsonify({"error": "Email contact not found"}), 404
    db.session.delete(email)
    db.session.commit()
    return jsonify({"message": "Email contact deleted"}), 200


@bp.route("/dlist/")
@login_required
def list_distrolists():
    from avantfax.auth.utils import get_current_user
    lists = db.session.query(DistributionList).order_by(DistributionList.list_name).all()
    user = get_current_user(session)
    return render_template("addressbook/distrolist.html", lists=lists, user=user, selected_list=None, message=None, inbox_count=0), 200


@bp.route("/dlist/", methods=["POST"])
@login_required
def create_distrolist():
    data = request.get_json(silent=True) or request.form
    list_name = data.get("list_name", "").strip()
    if not list_name:
        return jsonify({"error": "List name is required"}), 400
    dl = DistributionList(list_name=list_name)
    db.session.add(dl)
    db.session.commit()
    return redirect("/addressbook/dlist/")


@bp.route("/dlist/blank")
@login_required
def distrolist_blank():
    return render_template("addressbook/distrolist_edit.html", list=None, contacts=[], message=None), 200


@bp.route("/dlist/<int:dl_id>/edit")
@login_required
def edit_distrolist(dl_id):
    from avantfax.auth.utils import get_current_user
    dl = db.session.get(DistributionList, dl_id)
    if dl is None:
        return '<body style="margin:2em;color:red;">List not found</body>', 404
    import json
    try:
        contacts = json.loads(dl.list_data) if dl.list_data else []
    except (json.JSONDecodeError, TypeError):
        contacts = []
    return render_template("addressbook/distrolist_edit.html", list=dl, contacts=contacts, message=None), 200


@bp.route("/dlist/<int:dl_id>/edit", methods=["POST"])
@login_required
def update_distrolist(dl_id):
    dl = db.session.get(DistributionList, dl_id)
    if dl is None:
        return '<body style="margin:2em;color:red;">Not found</body>', 404
    data = request.form
    action = data.get("action")
    if action == "delete":
        db.session.delete(dl)
        db.session.commit()
        return '<script>parent.location.href="/addressbook/dlist/"</script>'
    if action == "savename" or action == "save":
        list_name = data.get("list_name", "").strip()
        if list_name:
            dl.list_name = list_name
        db.session.commit()
    import json
    try:
        contacts = json.loads(dl.list_data) if dl.list_data else []
    except (json.JSONDecodeError, TypeError):
        contacts = []
    return render_template("addressbook/distrolist_edit.html", list=dl, contacts=contacts, message="Updated"), 200


@bp.route("/dlist/<int:dl_id>/helper")
@login_required
def distrolist_helper(dl_id):
    return render_template("addressbook/distrolist_helper.html", dl_id=dl_id), 200


@bp.route("/dlist/<int:dl_id>", methods=["POST"])
@login_required
def update_distrolist_deprecated(dl_id):
    dl = db.session.get(DistributionList, dl_id)
    if dl is None:
        return jsonify({"error": "Distribution list not found"}), 404
    data = request.form
    action = data.get("action")
    if action == "delete":
        db.session.delete(dl)
        db.session.commit()
        return redirect("/addressbook/dlist/")
    list_name = data.get("list_name", "").strip()
    if list_name:
        dl.list_name = list_name
    db.session.commit()
    return redirect(f"/addressbook/dlist/{dl_id}/edit")

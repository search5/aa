from flask import Blueprint, request, jsonify, render_template, session, redirect

from avantfax.extensions import db
from avantfax.models.user import User
from avantfax.models.modem import Modem
from avantfax.models.routing import DIDRoute, BarcodeRoute
from avantfax.models.category import FaxCategory
from avantfax.models.cover import CoverPage
from avantfax.models.config import DynConf
from avantfax.models.syslog import SysLog
from avantfax.auth.decorators import admin_required
from avantfax.auth.utils import hash_password

bp = Blueprint("admin", __name__, url_prefix="/admin")


@bp.route("/")
@admin_required
def dashboard():
    from avantfax.auth.utils import get_current_user
    modems = db.session.query(Modem).order_by(Modem.device).all()
    users = db.session.query(User).filter_by(deleted=False).order_by(User.username).all()
    cur_user = get_current_user(session)
    return render_template("admin/dashboard.html", modems=modems, users=users, user=cur_user), 200


@bp.route("/users/")
@admin_required
def list_users():
    users = db.session.query(User).filter_by(deleted=False).order_by(User.username).all()
    from avantfax.auth.utils import get_current_user
    cur_user = get_current_user(session)
    return render_template("admin/users.html", users=users, user=cur_user), 200


@bp.route("/users/", methods=["POST"])
@admin_required
def create_user():
    data = request.get_json(silent=True) or request.form
    username = data.get("username", "").strip()
    password = data.get("password", "")
    email = data.get("email", "").strip()
    if not username or not password or not email:
        return jsonify({"error": "Username, password, and email are required"}), 400
    existing = db.session.query(User).filter_by(username=username).first()
    if existing:
        return jsonify({"error": "Username already exists"}), 409
    user = User(username=username, password_hash=hash_password(password), email=email, is_admin=data.get("is_admin", False))
    db.session.add(user)
    db.session.commit()
    if request.is_json:
        return jsonify({"id": user.id, "username": user.username}), 201
    return redirect("/admin/users/")


@bp.route("/users/<int:user_id>/edit", methods=["GET"])
@admin_required
def edit_user_form(user_id):
    from avantfax.auth.utils import get_current_user
    target = db.session.get(User, user_id)
    if target is None:
        return jsonify({"error": "User not found"}), 404
    cur_user = get_current_user(session)
    return render_template("admin/user_edit.html", target=target, user=cur_user, message=None, error=None), 200


@bp.route("/users/<int:user_id>/edit", methods=["POST"])
@admin_required
def edit_user_execute(user_id):
    target = db.session.get(User, user_id)
    if target is None:
        return jsonify({"error": "User not found"}), 404
    data = request.form
    if data.get("username", "").strip():
        target.username = data["username"].strip()
    if data.get("email", "").strip():
        target.email = data["email"].strip()
    if data.get("is_admin"):
        target.is_admin = data["is_admin"] == "1"
    if data.get("password", ""):
        target.password_hash = hash_password(data["password"])
    db.session.commit()
    return redirect("/admin/users/")


@bp.route("/users/<int:user_id>/toggle", methods=["POST"])
@admin_required
def toggle_user(user_id):
    user = db.session.get(User, user_id)
    if user is None:
        return jsonify({"error": "User not found"}), 404
    user.acc_enabled = not user.acc_enabled
    db.session.commit()
    if request.is_json:
        return jsonify({"message": "User toggled", "acc_enabled": user.acc_enabled}), 200
    return redirect("/admin/users/")


@bp.route("/users/<int:user_id>/delete", methods=["GET"])
@admin_required
def delete_user_confirm(user_id):
    from avantfax.auth.utils import get_current_user
    target = db.session.get(User, user_id)
    if target is None:
        return jsonify({"error": "User not found"}), 404
    cur_user = get_current_user(session)
    return render_template("admin/deluser.html", target_user=target, user=cur_user), 200


@bp.route("/users/<int:user_id>/delete", methods=["POST"])
@admin_required
def delete_user_execute(user_id):
    user = db.session.get(User, user_id)
    if user is None:
        return jsonify({"error": "User not found"}), 404
    user.deleted = True
    db.session.commit()
    return redirect("/admin/users/")


@bp.route("/users/<int:user_id>", methods=["DELETE"])
@admin_required
def delete_user(user_id):
    user = db.session.get(User, user_id)
    if user is None:
        return jsonify({"error": "User not found"}), 404
    user.deleted = True
    db.session.commit()
    return jsonify({"message": "User deleted"}), 200


@bp.route("/modems/")
@admin_required
def list_modems():
    modems = db.session.query(Modem).order_by(Modem.device).all()
    from avantfax.auth.utils import get_current_user
    cur_user = get_current_user(session)
    return render_template("admin/modems.html", modems=modems, user=cur_user), 200


@bp.route("/modems/blank")
@admin_required
def modem_blank():
    return '<body style="margin:2em;text-align:center;color:#9ca3af;font-family:sans-serif;">Select a modem to edit</body>', 200


@bp.route("/modems/<int:modem_id>/edit", methods=["GET"])
@admin_required
def edit_modem(modem_id):
    m = db.session.get(Modem, modem_id)
    if m is None:
        return '<body style="margin:2em;color:red;">Not found</body>', 404
    return render_template("admin/modem_edit.html", m=m, create=False, message=None, error=None), 200


@bp.route("/modems/<int:modem_id>/edit", methods=["POST"])
@admin_required
def update_modem(modem_id):
    m = db.session.get(Modem, modem_id)
    if m is None:
        return '<body style="margin:2em;color:red;">Not found</body>', 404
    if request.form.get("delete"):
        db.session.delete(m)
        db.session.commit()
        return '<script>parent.location.href="/admin/modems/"</script>'
    data = request.form
    if data.get("device", "").strip():
        m.device = data["device"].strip()
    m.alias = data.get("alias", "").strip() or None
    m.contact = data.get("contact", "").strip() or None
    m.printer = data.get("printer", "").strip() or None
    db.session.commit()
    return render_template("admin/modem_edit.html", m=m, message="Modem updated", error=None), 200


@bp.route("/modems/", methods=["POST"])
@admin_required
def create_modem():
    data = request.get_json(silent=True) or request.form
    device = data.get("device", "").strip()

    if not device:
        return jsonify({"error": "Device name is required"}), 400

    modem = Modem(
        device=device,
        alias=data.get("alias"),
        contact=data.get("contact"),
        printer=data.get("printer"),
    )
    db.session.add(modem)
    db.session.commit()

    if request.is_json:
        return jsonify({"id": modem.id, "device": modem.device}), 201
    return redirect("/admin/modems/")


@bp.route("/modems/<int:modem_id>", methods=["DELETE"])
@admin_required
def delete_modem(modem_id):
    modem = db.session.get(Modem, modem_id)
    if modem is None:
        return jsonify({"error": "Modem not found"}), 404
    db.session.delete(modem)
    db.session.commit()
    return jsonify({"message": "Modem deleted"}), 200


@bp.route("/did-routes/")
@admin_required
def list_did_routes():
    from avantfax.auth.utils import get_current_user
    routes = db.session.query(DIDRoute).all()
    cur_user = get_current_user(session)
    return render_template("admin/did_routes.html", routes=routes, user=cur_user), 200


@bp.route("/did-routes/blank")
@admin_required
def did_route_blank():
    return '<body style="margin:2em;text-align:center;color:#9ca3af;font-family:sans-serif;">Select an item to edit</body>', 200


@bp.route("/did-routes/<int:route_id>/edit", methods=["GET"])
@admin_required
def edit_did_route(route_id):
    r = db.session.get(DIDRoute, route_id)
    if r is None:
        return '<body style="margin:2em;color:red;">Not found</body>', 404
    fields = [
        {"label": "Route Code", "name": "route_code", "type": "text", "value": r.route_code, "required": True},
        {"label": "Alias", "name": "alias", "type": "text", "value": r.alias or ""},
        {"label": "Contact", "name": "contact", "type": "text", "value": r.contact or ""},
        {"label": "Printer", "name": "printer", "type": "text", "value": r.printer or ""},
    ]
    return render_template("admin/generic_edit.html", section="did-routes", fields=fields, item_id=r.id, create=False, message=None, error=None), 200


@bp.route("/did-routes/<int:route_id>/edit", methods=["POST"])
@admin_required
def update_did_route(route_id):
    r = db.session.get(DIDRoute, route_id)
    if r is None:
        return '<body style="margin:2em;color:red;">Not found</body>', 404
    if request.form.get("delete"):
        db.session.delete(r)
        db.session.commit()
        return '<script>parent.location.href="/admin/did-routes/"</script>'
    data = request.form
    if data.get("route_code", "").strip():
        r.route_code = data["route_code"].strip()
    r.alias = data.get("alias", "").strip() or None
    r.contact = data.get("contact", "").strip() or None
    r.printer = data.get("printer", "").strip() or None
    db.session.commit()
    fields = [
        {"label": "Route Code", "name": "route_code", "type": "text", "value": r.route_code, "required": True},
        {"label": "Alias", "name": "alias", "type": "text", "value": r.alias or ""},
        {"label": "Contact", "name": "contact", "type": "text", "value": r.contact or ""},
        {"label": "Printer", "name": "printer", "type": "text", "value": r.printer or ""},
    ]
    return render_template("admin/generic_edit.html", section="did-routes", fields=fields, item_id=r.id, create=False, message="DID route updated", error=None), 200


@bp.route("/did-routes/", methods=["POST"])
@admin_required
def create_did_route():
    data = request.get_json(silent=True) or request.form
    route_code = data.get("route_code", "").strip()

    if not route_code:
        return jsonify({"error": "Route code is required"}), 400

    route = DIDRoute(
        route_code=route_code,
        alias=data.get("alias"),
        contact=data.get("contact"),
        printer=data.get("printer"),
    )
    db.session.add(route)
    db.session.commit()

    return redirect("/admin/did-routes/")


@bp.route("/did-routes/<int:route_id>", methods=["DELETE"])
@admin_required
def delete_did_route(route_id):
    route = db.session.get(DIDRoute, route_id)
    if route is None:
        return jsonify({"error": "DID route not found"}), 404

    db.session.delete(route)
    db.session.commit()

    return jsonify({"message": "DID route deleted"}), 200


@bp.route("/barcode-routes/")
@admin_required
def list_barcode_routes():
    from avantfax.auth.utils import get_current_user
    routes = db.session.query(BarcodeRoute).all()
    cur_user = get_current_user(session)
    return render_template("admin/barcode_routes.html", routes=routes, user=cur_user), 200


@bp.route("/barcode-routes/blank")
@admin_required
def barcode_route_blank():
    return '<body style="margin:2em;text-align:center;color:#9ca3af;font-family:sans-serif;">Select an item to edit</body>', 200


@bp.route("/barcode-routes/<int:route_id>/edit", methods=["GET"])
@admin_required
def edit_barcode_route(route_id):
    r = db.session.get(BarcodeRoute, route_id)
    if r is None:
        return '<body style="margin:2em;color:red;">Not found</body>', 404
    fields = [
        {"label": "Barcode", "name": "barcode", "type": "text", "value": r.barcode, "required": True},
        {"label": "Alias", "name": "alias", "type": "text", "value": r.alias or ""},
        {"label": "Contact", "name": "contact", "type": "text", "value": r.contact or ""},
        {"label": "Printer", "name": "printer", "type": "text", "value": r.printer or ""},
    ]
    return render_template("admin/generic_edit.html", section="barcode-routes", fields=fields, item_id=r.id, create=False, message=None, error=None), 200


@bp.route("/barcode-routes/<int:route_id>/edit", methods=["POST"])
@admin_required
def update_barcode_route(route_id):
    r = db.session.get(BarcodeRoute, route_id)
    if r is None:
        return '<body style="margin:2em;color:red;">Not found</body>', 404
    if request.form.get("delete"):
        db.session.delete(r)
        db.session.commit()
        return '<script>parent.location.href="/admin/barcode-routes/"</script>'
    data = request.form
    if data.get("barcode", "").strip():
        r.barcode = data["barcode"].strip()
    r.alias = data.get("alias", "").strip() or None
    r.contact = data.get("contact", "").strip() or None
    r.printer = data.get("printer", "").strip() or None
    db.session.commit()
    fields = [
        {"label": "Barcode", "name": "barcode", "type": "text", "value": r.barcode, "required": True},
        {"label": "Alias", "name": "alias", "type": "text", "value": r.alias or ""},
        {"label": "Contact", "name": "contact", "type": "text", "value": r.contact or ""},
        {"label": "Printer", "name": "printer", "type": "text", "value": r.printer or ""},
    ]
    return render_template("admin/generic_edit.html", section="barcode-routes", fields=fields, item_id=r.id, create=False, message="Barcode route updated", error=None), 200


@bp.route("/barcode-routes/", methods=["POST"])
@admin_required
def create_barcode_route():
    data = request.get_json(silent=True) or request.form
    barcode = data.get("barcode", "").strip()

    if not barcode:
        return jsonify({"error": "Barcode is required"}), 400

    route = BarcodeRoute(
        barcode=barcode,
        alias=data.get("alias"),
        contact=data.get("contact"),
        printer=data.get("printer"),
    )
    db.session.add(route)
    db.session.commit()

    if request.is_json:
        return jsonify({"id": route.id, "barcode": route.barcode}), 201
    return redirect("/admin/barcode-routes/")


@bp.route("/barcode-routes/<int:route_id>", methods=["DELETE"])
@admin_required
def delete_barcode_route(route_id):
    route = db.session.get(BarcodeRoute, route_id)
    if route is None:
        return jsonify({"error": "Barcode route not found"}), 404
    db.session.delete(route)
    db.session.commit()
    return jsonify({"message": "Barcode route deleted"}), 200


@bp.route("/categories/")
@admin_required
def list_categories():
    from avantfax.auth.utils import get_current_user
    categories = db.session.query(FaxCategory).all()
    cur_user = get_current_user(session)
    return render_template("admin/categories.html", categories=categories, user=cur_user), 200


@bp.route("/categories/blank")
@admin_required
def category_blank():
    return '<body style="margin:2em;text-align:center;color:#9ca3af;font-family:sans-serif;">Select an item to edit</body>', 200


@bp.route("/categories/<int:cat_id>/edit", methods=["GET"])
@admin_required
def edit_category(cat_id):
    c = db.session.get(FaxCategory, cat_id)
    if c is None:
        return '<body style="margin:2em;color:red;">Not found</body>', 404
    fields = [
        {"label": "Name", "name": "name", "type": "text", "value": c.name, "required": True},
    ]
    return render_template("admin/generic_edit.html", section="categories", fields=fields, item_id=c.id, create=False, message=None, error=None), 200


@bp.route("/categories/<int:cat_id>/edit", methods=["POST"])
@admin_required
def update_category(cat_id):
    c = db.session.get(FaxCategory, cat_id)
    if c is None:
        return '<body style="margin:2em;color:red;">Not found</body>', 404
    if request.form.get("delete"):
        db.session.delete(c)
        db.session.commit()
        return '<script>parent.location.href="/admin/categories/"</script>'
    if request.form.get("name", "").strip():
        c.name = request.form["name"].strip()
    db.session.commit()
    fields = [
        {"label": "Name", "name": "name", "type": "text", "value": c.name, "required": True},
    ]
    return render_template("admin/generic_edit.html", section="categories", fields=fields, item_id=c.id, create=False, message="Category updated", error=None), 200


@bp.route("/categories/", methods=["POST"])
@admin_required
def create_category():
    data = request.get_json(silent=True) or request.form
    name = data.get("name", "").strip()

    if not name:
        return jsonify({"error": "Category name is required"}), 400

    cat = FaxCategory(name=name)
    db.session.add(cat)
    db.session.commit()

    if request.is_json:
        return jsonify({"id": cat.id, "name": cat.name}), 201
    return redirect("/admin/categories/")


@bp.route("/categories/<int:cat_id>", methods=["DELETE"])
@admin_required
def delete_category(cat_id):
    cat = db.session.get(FaxCategory, cat_id)
    if cat is None:
        return jsonify({"error": "Category not found"}), 404
    db.session.delete(cat)
    db.session.commit()
    return jsonify({"message": "Category deleted"}), 200


@bp.route("/cover-pages/")
@admin_required
def list_cover_pages():
    from avantfax.auth.utils import get_current_user
    cover_pages = db.session.query(CoverPage).all()
    cur_user = get_current_user(session)
    return render_template("admin/cover_pages.html", cover_pages=cover_pages, user=cur_user), 200


@bp.route("/cover-pages/blank")
@admin_required
def cover_page_blank():
    return '<body style="margin:2em;text-align:center;color:#9ca3af;font-family:sans-serif;">Select an item to edit</body>', 200


@bp.route("/cover-pages/<int:cp_id>/edit", methods=["GET"])
@admin_required
def edit_cover_page(cp_id):
    cp = db.session.get(CoverPage, cp_id)
    if cp is None:
        return '<body style="margin:2em;color:red;">Not found</body>', 404
    fields = [
        {"label": "Title", "name": "title", "type": "text", "value": cp.title, "required": True},
        {"label": "File", "name": "file", "type": "text", "value": cp.file, "required": True},
    ]
    return render_template("admin/generic_edit.html", section="cover-pages", fields=fields, item_id=cp.id, create=False, message=None, error=None), 200


@bp.route("/cover-pages/<int:cp_id>/edit", methods=["POST"])
@admin_required
def update_cover_page(cp_id):
    cp = db.session.get(CoverPage, cp_id)
    if cp is None:
        return '<body style="margin:2em;color:red;">Not found</body>', 404
    if request.form.get("delete"):
        db.session.delete(cp)
        db.session.commit()
        return '<script>parent.location.href="/admin/cover-pages/"</script>'
    data = request.form
    if data.get("title", "").strip():
        cp.title = data["title"].strip()
    if data.get("file", "").strip():
        cp.file = data["file"].strip()
    db.session.commit()
    fields = [
        {"label": "Title", "name": "title", "type": "text", "value": cp.title, "required": True},
        {"label": "File", "name": "file", "type": "text", "value": cp.file, "required": True},
    ]
    return render_template("admin/generic_edit.html", section="cover-pages", fields=fields, item_id=cp.id, create=False, message="Cover page updated", error=None), 200


@bp.route("/cover-pages/", methods=["POST"])
@admin_required
def create_cover_page():
    data = request.get_json(silent=True) or request.form
    title = data.get("title", "").strip()
    file = data.get("file", "").strip()
    if not title or not file:
        return jsonify({"error": "Title and file are required"}), 400
    cp = CoverPage(title=title, file=file)
    db.session.add(cp)
    db.session.commit()
    if request.is_json:
        return jsonify({"id": cp.id, "title": cp.title}), 201
    return redirect("/admin/cover-pages/")


@bp.route("/cover-pages/<int:cp_id>", methods=["DELETE"])
@admin_required
def delete_cover_page(cp_id):
    cp = db.session.get(CoverPage, cp_id)
    if cp is None:
        return jsonify({"error": "Cover page not found"}), 404

    db.session.delete(cp)
    db.session.commit()

    return jsonify({"message": "Cover page deleted"}), 200


@bp.route("/dynconf/")
@admin_required
def list_dynconf():
    entries = db.session.query(DynConf).all()
    from avantfax.auth.utils import get_current_user
    cur_user = get_current_user(session)
    return render_template("admin/dynconf.html", entries=entries, user=cur_user), 200


@bp.route("/dynconf/blank")
@admin_required
def dynconf_blank():
    return '<body style="margin:2em;text-align:center;color:#9ca3af;font-family:sans-serif;">Select an item to edit</body>', 200


@bp.route("/dynconf/<int:dc_id>/edit", methods=["GET"])
@admin_required
def edit_dynconf(dc_id):
    entry = db.session.get(DynConf, dc_id)
    if entry is None:
        return '<body style="margin:2em;color:red;">Not found</body>', 404
    fields = [
        {"label": "Device", "name": "device", "type": "text", "value": entry.device or ""},
        {"label": "Call ID", "name": "call_id", "type": "text", "value": entry.call_id or ""},
    ]
    return render_template("admin/generic_edit.html", section="dynconf", fields=fields, item_id=entry.id, create=False, message=None, error=None), 200


@bp.route("/dynconf/<int:dc_id>/edit", methods=["POST"])
@admin_required
def update_dynconf(dc_id):
    entry = db.session.get(DynConf, dc_id)
    if entry is None:
        return '<body style="margin:2em;color:red;">Not found</body>', 404
    if request.form.get("delete"):
        db.session.delete(entry)
        db.session.commit()
        return '<script>parent.location.href="/admin/dynconf/"</script>'
    data = request.form
    entry.device = data.get("device", "").strip() or None
    entry.call_id = data.get("call_id", "").strip() or None
    db.session.commit()
    fields = [
        {"label": "Device", "name": "device", "type": "text", "value": entry.device or ""},
        {"label": "Call ID", "name": "call_id", "type": "text", "value": entry.call_id or ""},
    ]
    return render_template("admin/generic_edit.html", section="dynconf", fields=fields, item_id=entry.id, create=False, message="Entry updated", error=None), 200


@bp.route("/dynconf/", methods=["POST"])
@admin_required
def create_dynconf():
    data = request.get_json(silent=True) or request.form
    entry = DynConf(
        device=data.get("device"),
        call_id=data.get("call_id"),
    )
    db.session.add(entry)
    db.session.commit()

    return redirect("/admin/dynconf/")


@bp.route("/dynconf/<int:dc_id>", methods=["DELETE"])
@admin_required
def delete_dynconf(dc_id):
    entry = db.session.get(DynConf, dc_id)
    if entry is None:
        return jsonify({"error": "Entry not found"}), 404
    db.session.delete(entry)
    db.session.commit()
    return jsonify({"message": "Entry deleted"}), 200


@bp.route("/syslog/")
@admin_required
def list_syslog():
    logs = db.session.query(SysLog).order_by(SysLog.id.desc()).limit(100).all()
    from avantfax.auth.utils import get_current_user
    cur_user = get_current_user(session)
    return render_template("admin/syslog.html", logs=logs, user=cur_user), 200


@bp.route("/system/")
@admin_required
def system_func():
    from avantfax.auth.utils import get_current_user
    cur_user = get_current_user(session)
    return render_template("admin/system_func.html", user=cur_user, message=None, error=None), 200


@bp.route("/system/", methods=["POST"])
@admin_required
def system_func_execute():
    action = request.form.get("action", "")
    import subprocess
    try:
        if action == "reboot":
            subprocess.run(["sudo", "/sbin/reboot"], capture_output=True, timeout=10)
        elif action == "shutdown":
            subprocess.run(["sudo", "/sbin/halt"], capture_output=True, timeout=10)
        elif action == "download_archive" and request.is_json:
            return jsonify({"message": "Archive download triggered"}), 200
        elif action == "download_db" and request.is_json:
            return jsonify({"message": "Database download triggered"}), 200
    except Exception as e:
        from avantfax.auth.utils import get_current_user
        cur_user = get_current_user(session)
        return render_template("admin/system_func.html", user=cur_user, error=str(e)), 500
    return redirect("/admin/system/")

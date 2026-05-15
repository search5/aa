from flask import Blueprint, request, jsonify, session, render_template, redirect

from avantfax.extensions import db
from avantfax.models.user import User, UserPassword
from avantfax.auth.utils import (
    hash_password,
    verify_password,
    login_user,
    logout_user,
    get_current_user,
    is_password_expired,
    check_password_reuse,
)
from avantfax.auth.decorators import login_required

bp = Blueprint("auth", __name__, url_prefix="/auth")


@bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "GET":
        return render_template("auth/login.html"), 200

    data = request.get_json(silent=True) or request.form
    username = data.get("username", "").strip()
    password = data.get("password", "")

    error = None
    if not username or not password:
        error = "Username and password required"
    else:
        user = db.session.query(User).filter_by(
            username=username, deleted=False, acc_enabled=True
        ).first()

        if user is None or not verify_password(password, user.password_hash):
            error = "Invalid username or password"
        else:
            login_user(session, user, ip=request.remote_addr)
            if is_password_expired(user):
                if request.is_json:
                    return jsonify({"message": "Login successful", "password_expired": True, "redirect": "/auth/change-password"}), 200
                return render_template("auth/login.html", error="Password expired. Please change it."), 401
            if request.is_json:
                return jsonify({"message": "Login successful", "user": {"id": user.id, "username": user.username, "is_admin": user.is_admin}}), 200
            return redirect("/inbox/")

    if error:
        if request.is_json:
            return jsonify({"error": error}), 401
        return render_template("auth/login.html", error=error), 401
    return redirect("/inbox/")


@bp.route("/logout")
def logout():
    logout_user(session)
    if request.is_json:
        return jsonify({"message": "Logged out successfully"}), 200
    return redirect("/auth/login")


@bp.route("/change-password", methods=["GET", "POST"])
@login_required
def change_password():
    if request.method == "GET":
        return render_template("auth/change_password.html", message=None, error=None), 200

    data = request.get_json(silent=True) or request.form
    current_password = data.get("current_password", "")
    new_password = data.get("new_password", "")
    confirm_password = data.get("confirm_password", "")
    error = None

    if not current_password or not new_password or not confirm_password:
        error = "All password fields are required"
    elif new_password != confirm_password:
        error = "New passwords do not match"
    elif len(new_password) < 8:
        error = "Password must be at least 8 characters"
    else:
        user = get_current_user(session)
        if user is None:
            error = "User not found"
        elif not verify_password(current_password, user.password_hash):
            error = "Current password is incorrect"
        elif check_password_reuse(user.id, new_password, db.session):
            error = "Password has been used before"
        else:
            old_hash = user.password_hash.decode("utf-8")
            user.password_hash = hash_password(new_password)
            db.session.add(UserPassword(user_id=user.id, pwd_hash=old_hash))
            db.session.commit()
            if request.is_json:
                return jsonify({"message": "Password changed successfully"}), 200
            return render_template("auth/change_password.html", message="Password changed successfully", error=None), 200

    status = 400
    if "Current password is incorrect" in error:
        status = 401
    if request.is_json:
        return jsonify({"error": error}), status
    return render_template("auth/change_password.html", message=None, error=error), status


@bp.route("/forgot", methods=["GET", "POST"])
def forgot():
    if request.method == "GET":
        return render_template("auth/forgot.html", message=None, error=None), 200

    data = request.get_json(silent=True) or request.form
    email = data.get("email", "").strip()
    msg = "If the email exists, a reset link has been sent"

    if not email:
        if request.is_json:
            return jsonify({"error": "Email is required"}), 400
        return render_template("auth/forgot.html", message=None, error="Email is required"), 400

    db.session.query(User).filter_by(email=email).first()
    if request.is_json:
        return jsonify({"message": msg}), 200
    return render_template("auth/forgot.html", message=msg, error=None), 200

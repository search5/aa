from unittest.mock import patch
from avantfax.extensions import db as _db
from avantfax.models.user import User
from avantfax.models.fax import Fax
from avantfax.auth.utils import hash_password


def login(client, app, username="testuser", is_admin=False):
    with app.app_context():
        u = _db.session.query(User).filter_by(username=username).first()
        if not u:
            u = User(username=username, password_hash=hash_password("pass"), email=f"{username}@t.com", is_admin=is_admin)
            _db.session.add(u); _db.session.commit()
        uid = u.id
    client.post("/auth/login", json={"username": username, "password": "pass"})
    return uid


class TestBaseTemplate:
    def test_base_renders(self, app):
        with app.test_request_context():
            from flask import render_template
            html = render_template("base.html", user={"name": "Test"})
            assert "AvantFAX" in html
            assert "Test" in html
            assert "Inbox" in html
            assert "Logout" in html

    def test_base_with_admin(self, app):
        with app.test_request_context():
            from flask import render_template
            html = render_template("base.html", user={"name": "Admin", "is_admin": True})
            assert "Admin" in html


class TestLoginTemplate:
    def test_login_form_fields(self, app):
        with app.test_request_context():
            from flask import render_template
            html = render_template("auth/login.html")
            assert "username" in html
            assert "password" in html
            assert "submit" in html

    def test_login_shows_error(self, app):
        with app.test_request_context():
            from flask import render_template
            html = render_template("auth/login.html", error="Invalid credentials")
            assert "Invalid" in html


class TestForgotTemplate:
    def test_forgot_form(self, app):
        with app.test_request_context():
            from flask import render_template
            html = render_template("auth/forgot.html")
            assert "email" in html


class TestChangePasswordTemplate:
    def test_change_password_form(self, app):
        with app.test_request_context():
            from flask import render_template
            html = render_template("auth/change_password.html")
            assert "current_password" in html or "Current Password" in html


class TestInboxTemplate:
    def test_inbox_empty(self, app):
        with app.test_request_context():
            from flask import render_template
            html = render_template("inbox/inbox.html", faxes=[], modems=[], page=1, pages=1, user={})
            assert "No faxes" in html

    def test_inbox_with_faxes(self, app):
        with app.test_request_context():
            from flask import render_template
            html = render_template("inbox/inbox.html", faxes=[{"id": 1, "fax_path": "/tmp/f.tiff", "pages": 2, "company": "TestCo", "get": lambda k, d=None: {"company":"TestCo","pages":2,"fax_path":"/tmp/f.tiff"}.get(k,d)}], modems=[], page=1, pages=1, user={})
            assert "TestCo" in html or "2" in html
            assert "Archive" in html


class TestSendFaxTemplate:
    def test_sendfax_form(self, app):
        with app.test_request_context():
            from flask import render_template
            html = render_template("sendfax/sendfax.html", user={}, cover_pages=[], message=None, error=None)
            assert "destination" in html or "Destination" in html


class TestArchiveTemplate:
    def test_archive_search_form(self, app):
        with app.test_request_context():
            from flask import render_template
            html = render_template("archive/archive.html", faxes=[], page=1, pages=1, user={})
            assert "Search" in html or "search" in html


class TestOutboxTemplate:
    def test_outbox_list(self, app):
        with app.test_request_context():
            from flask import render_template
            html = render_template("outbox/outbox.html", faxes=[], page=1, pages=1, user={})
            assert html is not None


class TestSettingsTemplate:
    def test_settings_form(self, app):
        with app.test_request_context():
            from flask import render_template
            html = render_template("settings/settings.html", user={"name": "Test", "email": "t@t.com"}, languages=[], message=None, error=None)
            assert "name" in html or "Name" in html


class TestViewFaxTemplate:
    def test_viewfax_renders(self, app):
        with app.test_request_context():
            from flask import render_template
            html = render_template("fax_view/viewfax.html", fax={"id": 1, "pages": 3}, pages_list=[], next_fid=None, prev_fid=None, user={})
            assert "3" in html


class TestErrorTemplates:
    def test_404(self, app):
        with app.test_request_context():
            from flask import render_template
            html = render_template("errors/404.html")
            assert "404" in html

    def test_500(self, app):
        with app.test_request_context():
            from flask import render_template
            html = render_template("errors/500.html")
            assert "500" in html


class TestAdminTemplate:
    def test_admin_users(self, app):
        with app.test_request_context():
            from flask import render_template
            html = render_template("admin/users.html", users=[], user={})
            assert "Users" in html

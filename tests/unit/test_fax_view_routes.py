import pytest
import io
import struct
from unittest.mock import patch, MagicMock, mock_open
from avantfax.extensions import db as _db
from avantfax.models.user import User
from avantfax.models.fax import Fax
from avantfax.auth.utils import hash_password


def create_user(app, username="testuser"):
    with app.app_context():
        user = User(
            username=username,
            password_hash=hash_password("testpass"),
            email=f"{username}@test.com",
        )
        _db.session.add(user)
        _db.session.commit()
        return user.id


def create_fax(app, fax_path="/tmp/test_fax.tiff", pages=3, user_id=None):
    with app.app_context():
        fax = Fax(fax_path=fax_path, pages=pages, user_id=user_id, is_inbox=True)
        _db.session.add(fax)
        _db.session.commit()
        return fax.id


def login(client, app, username="testuser"):
    with app.app_context():
        user = _db.session.query(User).filter_by(username=username).first()
        if not user:
            uid = create_user(app, username=username)
        else:
            uid = user.id
    client.post("/auth/login", json={"username": username, "password": "testpass"})
    return uid if isinstance(uid, int) else uid.id


class TestFaxViewPage:
    def test_fax_page_requires_auth(self, client):
        resp = client.get("/fax/1/page/1")
        assert resp.status_code == 401

    def test_fax_page_not_found(self, client, app):
        login(client, app)
        resp = client.get("/fax/999/page/1")
        assert resp.status_code == 404

    def test_fax_page_invalid_page_number(self, client, app):
        uid = login(client, app)
        fax_id = create_fax(app, user_id=uid)
        resp = client.get(f"/fax/{fax_id}/page/0")
        assert resp.status_code == 400

    def test_fax_page_exceeds_total(self, client, app):
        uid = login(client, app)
        fax_id = create_fax(app, pages=2, user_id=uid)
        resp = client.get(f"/fax/{fax_id}/page/5")
        assert resp.status_code == 404


class TestFaxViewPDF:
    def test_fax_pdf_requires_auth(self, client):
        resp = client.get("/fax/1/pdf")
        assert resp.status_code == 401

    def test_fax_pdf_not_found(self, client, app):
        login(client, app)
        resp = client.get("/fax/999/pdf")
        assert resp.status_code == 404


class TestFaxRotate:
    def test_rotate_requires_auth(self, client):
        resp = client.post("/fax/1/rotate")
        assert resp.status_code == 401

    def test_rotate_not_found(self, client, app):
        login(client, app)
        resp = client.post("/fax/999/rotate")
        assert resp.status_code == 404

    @patch("os.path.exists", return_value=True)
    def test_rotate_success(self, mock_exists, client, app):
        uid = login(client, app)
        fax_id = create_fax(app, user_id=uid)
        resp = client.post(f"/fax/{fax_id}/rotate")
        assert resp.status_code in (200, 302)


class TestFaxRefax:
    def test_refax_requires_auth(self, client):
        resp = client.post("/fax/1/refax")
        assert resp.status_code == 401

    def test_refax_not_found(self, client, app):
        login(client, app)
        resp = client.post("/fax/999/refax")
        assert resp.status_code == 404

    def test_refax_success(self, client, app):
        uid = login(client, app)
        fax_id = create_fax(app, user_id=uid)
        resp = client.post(
            f"/fax/{fax_id}/refax",
            json={"destination": "+1234567890"},
        )
        assert resp.status_code == 200


class TestFaxTxReport:
    def test_txreport_requires_auth(self, client):
        resp = client.get("/fax/1/txreport")
        assert resp.status_code == 401

    def test_txreport_not_found(self, client, app):
        login(client, app)
        resp = client.get("/fax/999/txreport")
        assert resp.status_code == 404

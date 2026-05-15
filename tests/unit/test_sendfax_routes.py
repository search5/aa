import io
from unittest.mock import patch, MagicMock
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


def login(client, app, username="testuser"):
    with app.app_context():
        user = _db.session.query(User).filter_by(username=username).first()
        if not user:
            uid = create_user(app, username=username)
        else:
            uid = user.id
    client.post("/auth/login", json={"username": username, "password": "testpass"})
    return uid if isinstance(uid, int) else uid.id


class TestSendFax:
    def test_send_fax_page_requires_auth(self, client):
        resp = client.get("/sendfax/")
        assert resp.status_code == 401

    def test_send_fax_page_authenticated(self, client, app):
        uid = login(client, app)
        resp = client.get("/sendfax/")
        assert resp.status_code == 200

    def test_submit_requires_auth(self, client):
        resp = client.post("/sendfax/", data={})
        assert resp.status_code == 401

    def test_submit_missing_destination(self, client, app):
        uid = login(client, app)
        resp = client.post("/sendfax/", json={"file": "test"})
        assert resp.status_code == 400
        assert "destination" in resp.json["error"].lower()

    def test_submit_missing_file(self, client, app):
        uid = login(client, app)
        resp = client.post(
            "/sendfax/", json={"destination": "+1234567890"}
        )
        assert resp.status_code == 400
        assert "file" in resp.json["error"].lower()

    @patch("avantfax.sendfax.routes.sendfax_command")
    def test_submit_success(self, mock_sendfax, client, app):
        mock_sendfax.return_value = (0, "Job 123", "")
        uid = login(client, app)
        data = {
            "destination": "+1234567890",
            "file": ("test.tiff", b"fake tiff content", "image/tiff"),
        }
        resp = client.post(
            "/sendfax/",
            data={**data, "file": (io.BytesIO(b"fake tiff"), "test.tiff")},
            content_type="multipart/form-data",
        )
        assert resp.status_code == 200

    def test_submit_empty_filename(self, client, app):
        uid = login(client, app)
        resp = client.post(
            "/sendfax/",
            data={
                "destination": "+1234567890",
                "file": (io.BytesIO(b""), ""),
            },
            content_type="multipart/form-data",
        )
        assert resp.status_code == 400

    @patch("avantfax.sendfax.routes.sendfax_command")
    def test_submit_with_cover(self, mock_sendfax, client, app):
        mock_sendfax.return_value = (0, "Job 124", "")
        uid = login(client, app)
        with app.app_context():
            from avantfax.models.cover import CoverPage
            cp = CoverPage(title="Standard", file="standard.ps")
            _db.session.add(cp)
            _db.session.commit()
            cpid = cp.id
        resp = client.post(
            "/sendfax/",
            data={
                "destination": "+1234567890",
                "file": (io.BytesIO(b"fake tiff"), "test.tiff"),
                "cover_id": str(cpid),
            },
            content_type="multipart/form-data",
        )
        assert resp.status_code == 200

    @patch("avantfax.sendfax.routes.sendfax_command")
    def test_submit_hylafax_failure(self, mock_sendfax, client, app):
        mock_sendfax.return_value = (1, "", "Error: no modem available")
        uid = login(client, app)
        resp = client.post(
            "/sendfax/",
            data={
                "destination": "+1234567890",
                "file": (io.BytesIO(b"fake ps"), "test.ps"),
            },
            content_type="multipart/form-data",
        )
        assert resp.status_code == 500

    def test_submit_invalid_file_extension(self, client, app):
        uid = login(client, app)
        resp = client.post(
            "/sendfax/",
            data={
                "destination": "+1234567890",
                "file": (io.BytesIO(b"fake"), "test.exe"),
            },
            content_type="multipart/form-data",
        )
        assert resp.status_code == 400

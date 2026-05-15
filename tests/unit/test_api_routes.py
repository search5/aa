from unittest.mock import patch, MagicMock
from avantfax.extensions import db as _db
from avantfax.models.user import User
from avantfax.models.fax import Fax
from avantfax.models.address_book import AddressBook, AddressBookFax, AddressBookEmail
from avantfax.models.distribution_list import DistributionList
from avantfax.models.modem import Modem
from avantfax.models.category import FaxCategory
from avantfax.models.cover import CoverPage
from avantfax.models.config import DynConf
from avantfax.models.syslog import SysLog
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


class TestApiInboxRefresh:
    def test_inbox_refresh_requires_auth(self, client):
        resp = client.get("/api/inbox/refresh")
        assert resp.status_code == 401

    def test_inbox_refresh(self, client, app):
        uid = login(client, app)
        with app.app_context():
            f1 = Fax(fax_path="/tmp/f1.tiff", is_inbox=True, user_id=uid)
            f2 = Fax(fax_path="/tmp/f2.tiff", is_inbox=True)
            _db.session.add_all([f1, f2])
            _db.session.commit()
        resp = client.get("/api/inbox/refresh")
        assert resp.status_code == 200
        assert len(resp.json["faxes"]) == 2

    def test_inbox_refresh_filtered(self, client, app):
        uid = login(client, app)
        with app.app_context():
            f1 = Fax(fax_path="/tmp/f1.tiff", is_inbox=True, user_id=uid)
            f2 = Fax(fax_path="/tmp/f2.tiff", is_inbox=True)
            _db.session.add_all([f1, f2])
            _db.session.commit()
        resp = client.get(f"/api/inbox/refresh?user_id={uid}")
        assert resp.status_code == 200
        assert len(resp.json["faxes"]) == 1


class TestApiBatchDelete:
    def test_batch_delete_requires_auth(self, client):
        resp = client.post("/api/fax/batch-delete", json={"ids": [1, 2]})
        assert resp.status_code == 401

    def test_batch_delete(self, client, app):
        uid = login(client, app)
        ids = []
        with app.app_context():
            for i in range(3):
                f = Fax(fax_path=f"/tmp/batch_{i}.tiff", is_inbox=True)
                _db.session.add(f)
                _db.session.commit()
                ids.append(f.id)
        resp = client.post("/api/fax/batch-delete", json={"ids": ids[:2]})
        assert resp.status_code == 200
        assert resp.json["deleted"] == 2


class TestApiBatchArchive:
    def test_batch_archive(self, client, app):
        uid = login(client, app)
        ids = []
        with app.app_context():
            for i in range(3):
                f = Fax(fax_path=f"/tmp/arch_{i}.tiff", is_inbox=True)
                _db.session.add(f)
                _db.session.commit()
                ids.append(f.id)
        resp = client.post("/api/fax/batch-archive", json={"ids": ids})
        assert resp.status_code == 200
        assert resp.json["archived"] == 3


class TestApiAddressBookSearch:
    def test_search_requires_auth(self, client):
        resp = client.get("/api/addressbook/search?q=test")
        assert resp.status_code == 401

    def test_search(self, client, app):
        uid = login(client, app)
        with app.app_context():
            ab = AddressBook(company="Test Corp")
            _db.session.add(ab)
            _db.session.commit()
            _db.session.add(AddressBookFax(
                address_book_id=ab.id, fax_number="+1234567890"
            ))
            _db.session.commit()
        resp = client.get("/api/addressbook/search?q=Test")
        assert resp.status_code == 200
        assert len(resp.json["results"]) >= 1

    def test_search_empty_query(self, client, app):
        uid = login(client, app)
        resp = client.get("/api/addressbook/search?q=")
        assert resp.status_code == 200
        assert resp.json["results"] == []


class TestApiModemStatus:
    def test_modem_status_requires_auth(self, client):
        resp = client.get("/api/modem/status")
        assert resp.status_code == 401

    def test_modem_status(self, client, app):
        uid = login(client, app)
        with app.app_context():
            _db.session.add(Modem(device="ttyS0", alias="Modem1"))
            _db.session.commit()
        resp = client.get("/api/modem/status")
        assert resp.status_code == 200
        assert len(resp.json["modems"]) == 1

    @patch("avantfax.api.routes.get_modem_status_from_hylafax")
    def test_modem_status_with_polling(self, mock_status, client, app):
        mock_status.return_value = {"status": "Running and idle", "class": "idle"}
        uid = login(client, app)
        with app.app_context():
            _db.session.add(Modem(device="ttyS0", alias="Modem1"))
            _db.session.commit()
        resp = client.get("/api/modem/status?poll=true")
        assert resp.status_code == 200
        assert resp.json["modems"][0]["status"] == "Running and idle"


class TestApiDistroList:
    def test_distro_contacts_requires_auth(self, client):
        resp = client.get("/api/distrolist/1/contacts")
        assert resp.status_code == 401

    def test_distro_contacts(self, client, app):
        uid = login(client, app)
        dl_id = None
        with app.app_context():
            dl = DistributionList(
                list_name="Team",
                list_data='[{"name": "Alice", "fax": "+123"}]',
            )
            _db.session.add(dl)
            _db.session.commit()
            dl_id = dl.id
        resp = client.get(f"/api/distrolist/{dl_id}/contacts")
        assert resp.status_code == 200
        assert resp.json["contacts"] is not None


class TestApiPrefillTo:
    def test_prefill_requires_auth(self, client):
        resp = client.get("/api/addressbook/prefill/1")
        assert resp.status_code == 401

    def test_prefill_success(self, client, app):
        uid = login(client, app)
        fnid = None
        with app.app_context():
            ab = AddressBook(company="TestCo")
            _db.session.add(ab)
            _db.session.commit()
            fax = AddressBookFax(
                address_book_id=ab.id, fax_number="+123",
                to_person="John", to_location="Seoul", to_voicenumber="+456",
            )
            _db.session.add(fax)
            _db.session.commit()
            fnid = fax.id
        resp = client.get(f"/api/addressbook/prefill/{fnid}")
        assert resp.status_code == 200
        assert resp.json["to_person"] == "John"
        assert resp.json["to_company"] == "TestCo"
        assert resp.json["to_location"] == "Seoul"

    def test_prefill_not_found(self, client, app):
        uid = login(client, app)
        resp = client.get("/api/addressbook/prefill/999")
        assert resp.status_code == 404


class TestApiFaxAlter:
    def test_faxalter_requires_auth(self, client):
        resp = client.post("/api/fax/alter/1", json={})
        assert resp.status_code == 401

    @patch("avantfax.api.routes.subprocess.run")
    def test_faxalter_success(self, mock_run, client, app):
        mock_run.return_value = MagicMock(returncode=0, stdout="", stderr="")
        uid = login(client, app)
        resp = client.post("/api/fax/alter/1", json={
            "destination": "+123", "priority": 127,
        })
        assert resp.status_code == 200

    @patch("avantfax.api.routes.subprocess.run")
    def test_faxalter_hylafax_failure(self, mock_run, client, app):
        mock_run.return_value = MagicMock(returncode=1, stdout="", stderr="error")
        uid = login(client, app)
        resp = client.post("/api/fax/alter/1", json={"destination": "+123"})
        assert resp.status_code == 500


class TestApiSetNote:
    def test_set_note_requires_auth(self, client):
        resp = client.post("/api/fax/1/note", json={"description": "test"})
        assert resp.status_code == 401

    def test_set_note_success(self, client, app):
        uid = login(client, app)
        fax_id = None
        with app.app_context():
            f = Fax(fax_path="/tmp/f.tiff", is_inbox=True)
            _db.session.add(f)
            _db.session.commit()
            fax_id = f.id
        resp = client.post(f"/api/fax/{fax_id}/note", json={
            "description": "Important document",
            "category": 1,
        })
        assert resp.status_code == 200
        assert resp.json["description"] == "Important document"

    def test_set_note_not_found(self, client, app):
        uid = login(client, app)
        resp = client.post("/api/fax/999/note", json={"description": "test"})
        assert resp.status_code == 404


class TestApiEmailFax:
    def test_email_fax_requires_auth(self, client):
        resp = client.post("/api/fax/1/email", json={})
        assert resp.status_code == 401

    def test_email_fax_missing_recipients(self, client, app):
        uid = login(client, app)
        fax_id = None
        with app.app_context():
            f = Fax(fax_path="/tmp/f.pdf", is_inbox=True)
            _db.session.add(f); _db.session.commit()
            fax_id = f.id
        resp = client.post(f"/api/fax/{fax_id}/email", json={})
        assert resp.status_code == 400

    @patch("avantfax.api.routes.send_email")
    def test_email_fax_success(self, mock_send, client, app):
        mock_send.return_value = True
        uid = login(client, app)
        fax_id = None
        with app.app_context():
            f = Fax(fax_path="/tmp/fax.pdf", is_inbox=True, pages=3)
            _db.session.add(f)
            _db.session.commit()
            fax_id = f.id
        resp = client.post(f"/api/fax/{fax_id}/email", json={
            "emails": "user@test.com",
            "subject": "Fax Document",
        })
        assert resp.status_code == 200


class TestApiAdminFax2Email:
    def test_fax2email_list_requires_admin(self, client, app):
        uid = login(client, app, "regular")
        resp = client.get("/api/admin/fax2email/")
        assert resp.status_code == 403

    def test_fax2email_list(self, client, app):
        with app.app_context():
            u = User(username="admin_user2", password_hash=hash_password("pass"), email="a2@t.com", is_admin=True)
            _db.session.add(u); _db.session.commit()
        client.post("/auth/login", json={"username": "admin_user2", "password": "pass"})
        resp = client.get("/api/admin/fax2email/")
        assert resp.status_code == 200

    def test_fax2email_update(self, client, app):
        with app.app_context():
            u = User(username="admin_user3", password_hash=hash_password("pass"), email="a3@t.com", is_admin=True)
            _db.session.add(u); _db.session.commit()
            ab = AddressBook(company="FaxCo")
            _db.session.add(ab)
            _db.session.commit()
            fax = AddressBookFax(address_book_id=ab.id, fax_number="+123")
            _db.session.add(fax)
            _db.session.commit()
            fid = fax.id
        client.post("/auth/login", json={"username": "admin_user3", "password": "pass"})
        resp = client.post(f"/api/admin/fax2email/{fid}", json={
            "email": "fax@test.com", "printer": "hp123",
        })
        assert resp.status_code == 200
        assert resp.json["email"] == "fax@test.com"


class TestApiAdminSystemFunc:
    def test_system_func_requires_admin(self, client, app):
        uid = login(client, app, "regular")
        resp = client.post("/api/admin/system/reboot")
        assert resp.status_code == 403

    @patch("avantfax.api.routes.subprocess.run")
    def test_system_reboot(self, mock_run, client, app):
        mock_run.return_value = MagicMock(returncode=0)
        with app.app_context():
            u = User(username="admin_sys", password_hash=hash_password("pass"), email="as@t.com", is_admin=True)
            _db.session.add(u); _db.session.commit()
        client.post("/auth/login", json={"username": "admin_sys", "password": "pass"})
        resp = client.post("/api/admin/system/reboot")
        assert resp.status_code == 200


class TestApiAdminSysLog:
    def test_syslog_search_requires_admin(self, client, app):
        uid = login(client, app, "regular")
        resp = client.get("/api/admin/syslog/search")
        assert resp.status_code == 403

    def test_syslog_search(self, client, app):
        with app.app_context():
            u = User(username="admin_log1", password_hash=hash_password("pass"), email="al1@t.com", is_admin=True)
            _db.session.add(u); _db.session.commit()
            _db.session.add(SysLog(log_text="Test log"))
            _db.session.commit()
        client.post("/auth/login", json={"username": "admin_log1", "password": "pass"})
        resp = client.get("/api/admin/syslog/search")
        assert resp.status_code == 200
        assert len(resp.json["logs"]) >= 1

    def test_syslog_search_with_keyword(self, client, app):
        with app.app_context():
            u = User(username="admin_log2", password_hash=hash_password("pass"), email="al2@t.com", is_admin=True)
            _db.session.add(u); _db.session.commit()
            _db.session.add_all([
                SysLog(log_text="fax received"),
                SysLog(log_text="user login"),
            ])
            _db.session.commit()
        client.post("/auth/login", json={"username": "admin_log2", "password": "pass"})
        resp = client.get("/api/admin/syslog/search?kw=fax")
        assert resp.status_code == 200
        assert len(resp.json["logs"]) == 1


class TestApiAssignFax:
    def test_assign_fax_requires_auth(self, client):
        resp = client.post("/api/fax/1/assign-company", json={})
        assert resp.status_code == 401

    def test_assign_fax_to_new_company(self, client, app):
        uid = login(client, app)
        fax_id = None
        with app.app_context():
            f = Fax(fax_path="/tmp/f.tiff", is_inbox=True)
            _db.session.add(f)
            _db.session.commit()
            fax_id = f.id
        resp = client.post(f"/api/fax/{fax_id}/assign-company", json={
            "company": "NewCo",
        })
        assert resp.status_code == 200
        assert resp.json["company"] == "NewCo"


class TestApiVCardImport:
    def test_vcard_import_requires_auth(self, client):
        resp = client.post("/api/addressbook/vcard-import")
        assert resp.status_code == 401

    def test_vcard_import_success(self, client, app):
        uid = login(client, app)
        import io
        vcard_data = "BEGIN:VCARD\nFN:John Doe\nORG:TestCo\nTEL;FAX:+123456\nEND:VCARD"
        resp = client.post(
            "/api/addressbook/vcard-import",
            data={"file": (io.BytesIO(vcard_data.encode()), "contacts.vcf")},
            content_type="multipart/form-data",
        )
        assert resp.status_code == 200
        assert resp.json["imported"] > 0

    def test_vcard_import_no_file(self, client, app):
        uid = login(client, app)
        resp = client.post("/api/addressbook/vcard-import")
        assert resp.status_code == 400

    def test_vcard_import_email_only(self, client, app):
        uid = login(client, app)
        import io
        vcard = "BEGIN:VCARD\nFN:Alice\nEMAIL:alice@test.com\nEND:VCARD"
        resp = client.post("/api/addressbook/vcard-import",
            data={"file": (io.BytesIO(vcard.encode()), "contacts.vcf")},
            content_type="multipart/form-data")
        assert resp.status_code == 200
        assert resp.json["imported"] > 0


class TestApiHtmxDialogs:
    def test_note_form_requires_auth(self, client):
        resp = client.get("/api/fax/1/note-form")
        assert resp.status_code == 401

    def test_note_form_renders(self, client, app):
        uid = login(client, app)
        with app.app_context():
            f = Fax(fax_path="/tmp/f.tiff", is_inbox=True)
            _db.session.add(f); _db.session.commit()
            fid = f.id
        resp = client.get(f"/api/fax/{fid}/note-form")
        assert resp.status_code == 200
        assert "description" in resp.text

    def test_delete_confirm_requires_auth(self, client):
        resp = client.get("/api/fax/1/delete-confirm")
        assert resp.status_code == 401

    def test_delete_confirm_renders(self, client, app):
        uid = login(client, app)
        with app.app_context():
            f = Fax(fax_path="/tmp/f.tiff", is_inbox=True)
            _db.session.add(f); _db.session.commit()
            fid = f.id
        resp = client.get(f"/api/fax/{fid}/delete-confirm")
        assert resp.status_code == 200
        assert "Delete" in resp.text

    def test_alter_form_requires_auth(self, client):
        resp = client.get("/api/fax/alter-form?jid=1")
        assert resp.status_code == 401

    def test_alter_form_renders(self, client, app):
        uid = login(client, app)
        resp = client.get("/api/fax/alter-form?jid=1")
        assert resp.status_code == 200
        assert "destination" in resp.text

    def test_email_form_requires_auth(self, client):
        resp = client.get("/api/fax/1/email-form")
        assert resp.status_code == 401

    def test_email_form_renders(self, client, app):
        uid = login(client, app)
        with app.app_context():
            f = Fax(fax_path="/tmp/f.pdf", is_inbox=True)
            _db.session.add(f); _db.session.commit()
            fid = f.id
        resp = client.get(f"/api/fax/{fid}/email-form")
        assert resp.status_code == 200
        assert "emails" in resp.text or "Email" in resp.text


class TestApiAdminFax2EmailNotFound:
    def test_fax2email_not_found(self, client, app):
        with app.app_context():
            u = User(username="admin_f2e", password_hash=hash_password("pass"), email="f2e@t.com", is_admin=True)
            _db.session.add(u); _db.session.commit()
        client.post("/auth/login", json={"username": "admin_f2e", "password": "pass"})
        resp = client.post("/api/admin/fax2email/999", json={"email": "t@t.com"})
        assert resp.status_code == 404


class TestApiAdminSystemUnknown:
    def test_system_unknown_action(self, client, app):
        with app.app_context():
            u = User(username="admin_sys2", password_hash=hash_password("pass"), email="as2@t.com", is_admin=True)
            _db.session.add(u); _db.session.commit()
        client.post("/auth/login", json={"username": "admin_sys2", "password": "pass"})
        resp = client.post("/api/admin/system/unknown")
        assert resp.status_code == 400


class TestApiSyslogDateSearch:
    def test_syslog_search_by_year(self, client, app):
        with app.app_context():
            u = User(username="admin_ld", password_hash=hash_password("pass"), email="ld@t.com", is_admin=True)
            _db.session.add(u); _db.session.commit()
            _db.session.add(SysLog(log_text="yearly log"))
            _db.session.commit()
        client.post("/auth/login", json={"username": "admin_ld", "password": "pass"})
        resp = client.get("/api/admin/syslog/search?year=2026")
        assert resp.status_code == 200

    def test_syslog_search_by_month(self, client, app):
        with app.app_context():
            u = User(username="admin_lm", password_hash=hash_password("pass"), email="lm@t.com", is_admin=True)
            _db.session.add(u); _db.session.commit()
        client.post("/auth/login", json={"username": "admin_lm", "password": "pass"})
        resp = client.get("/api/admin/syslog/search?year=2026&month=1")
        assert resp.status_code == 200

    def test_syslog_search_by_day(self, client, app):
        with app.app_context():
            u = User(username="admin_ldd", password_hash=hash_password("pass"), email="ldd@t.com", is_admin=True)
            _db.session.add(u); _db.session.commit()
        client.post("/auth/login", json={"username": "admin_ldd", "password": "pass"})
        resp = client.get("/api/admin/syslog/search?year=2026&month=1&day=15")
        assert resp.status_code == 200


class TestApiAssignFaxToExisting:
    def test_assign_to_existing_company(self, client, app):
        uid = login(client, app)
        with app.app_context():
            ab = AddressBook(company="ExistingCo")
            _db.session.add(ab); _db.session.commit()
            f = Fax(fax_path="/tmp/f2.tiff", is_inbox=True)
            _db.session.add(f); _db.session.commit()
            fid, cid = f.id, ab.id
        resp = client.post(f"/api/fax/{fid}/assign-company", json={"abook_id": cid})
        assert resp.status_code == 200
        assert resp.json["company"] == "ExistingCo"

    def test_assign_no_company(self, client, app):
        uid = login(client, app)
        with app.app_context():
            f = Fax(fax_path="/tmp/f3.tiff", is_inbox=True)
            _db.session.add(f); _db.session.commit()
            fid = f.id
        resp = client.post(f"/api/fax/{fid}/assign-company", json={})
        assert resp.status_code == 400

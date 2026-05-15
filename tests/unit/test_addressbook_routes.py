from avantfax.extensions import db as _db
from avantfax.models.user import User
from avantfax.models.address_book import AddressBook, AddressBookFax, AddressBookEmail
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


class TestAddressBookList:
    def test_list_requires_auth(self, client):
        resp = client.get("/addressbook/")
        assert resp.status_code == 401

    def test_list_empty(self, client, app):
        login(client, app)
        resp = client.get("/addressbook/")
        assert resp.status_code == 200

    def test_list_with_entries(self, client, app):
        uid = login(client, app)
        with app.app_context():
            ab1 = AddressBook(company="Company A")
            ab2 = AddressBook(company="Company B")
            _db.session.add_all([ab1, ab2])
            _db.session.commit()
        resp = client.get("/addressbook/")
        assert resp.status_code == 200


class TestAddressBookCreate:
    def test_create_requires_auth(self, client):
        resp = client.post("/addressbook/", json={"company": "New Co"})
        assert resp.status_code == 401

    def test_create_success(self, client, app):
        uid = login(client, app)
        resp = client.post(
            "/addressbook/", json={"company": "New Company"}
        )
        assert resp.status_code == 201
        assert resp.json["company"] == "New Company"

    def test_create_duplicate(self, client, app):
        uid = login(client, app)
        with app.app_context():
            _db.session.add(AddressBook(company="Unique"))
            _db.session.commit()
        resp = client.post(
            "/addressbook/", json={"company": "Unique"}
        )
        assert resp.status_code == 409


class TestAddressBookFax:
    def test_list_faxes_requires_auth(self, client):
        resp = client.get("/addressbook/1/faxes")
        assert resp.status_code == 401

    def test_create_fax_requires_auth(self, client):
        resp = client.post(
            "/addressbook/1/faxes", json={"fax_number": "+123"}
        )
        assert resp.status_code == 401

    def test_create_fax_success(self, client, app):
        uid = login(client, app)
        ab_id = None
        with app.app_context():
            ab = AddressBook(company="Fax Test")
            _db.session.add(ab)
            _db.session.commit()
            ab_id = ab.id
        resp = client.post(
            f"/addressbook/{ab_id}/faxes",
            json={"fax_number": "+1234567890"},
        )
        assert resp.status_code == 201
        assert resp.json["fax_number"] == "+1234567890"

    def test_delete_fax_success(self, client, app):
        uid = login(client, app)
        fax_id = None
        with app.app_context():
            ab = AddressBook(company="Del Fax")
            _db.session.add(ab)
            _db.session.commit()
            fax = AddressBookFax(
                address_book_id=ab.id, fax_number="+111"
            )
            _db.session.add(fax)
            _db.session.commit()
            fax_id = fax.id
        resp = client.delete(f"/addressbook/faxes/{fax_id}")
        assert resp.status_code == 200


class TestAddressBookEmail:
    def test_create_email_success(self, client, app):
        uid = login(client, app)
        ab_id = None
        with app.app_context():
            ab = AddressBook(company="Email Test")
            _db.session.add(ab)
            _db.session.commit()
            ab_id = ab.id
        resp = client.post(
            f"/addressbook/{ab_id}/emails",
            json={
                "contact_name": "Alice",
                "contact_email": "alice@test.com",
            },
        )
        assert resp.status_code == 201
        assert resp.json["contact_email"] == "alice@test.com"

    def test_delete_email_success(self, client, app):
        uid = login(client, app)
        email_id = None
        with app.app_context():
            ab = AddressBook(company="Del Email")
            _db.session.add(ab)
            _db.session.commit()
            email = AddressBookEmail(
                address_book_id=ab.id, contact_email="del@test.com"
            )
            _db.session.add(email)
            _db.session.commit()
            email_id = email.id
        resp = client.delete(f"/addressbook/emails/{email_id}")
        assert resp.status_code == 200


class TestDistributionList:
    def test_list_distro_requires_auth(self, client):
        resp = client.get("/addressbook/dlist/")
        assert resp.status_code == 401

    def test_create_distro_success(self, client, app):
        login(client, app)
        resp = client.post(
            "/addressbook/dlist/",
            data={"list_name": "Team"},
        )
        assert resp.status_code in (200, 201, 302)

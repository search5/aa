from avantfax.extensions import db
from avantfax.models.address_book import AddressBook, AddressBookFax, AddressBookEmail
from avantfax.models.category import FaxCategory


class TestAddressBookModel:
    def test_create_address_book(self, app):
        with app.app_context():
            ab = AddressBook(company="Test Corp")
            db.session.add(ab)
            db.session.commit()
            assert ab.id is not None

    def test_address_book_nullable_company(self, app):
        with app.app_context():
            ab = AddressBook()
            db.session.add(ab)
            db.session.commit()
            assert ab.id is not None


class TestAddressBookFaxModel:
    def test_create_fax_contact(self, app):
        with app.app_context():
            ab = AddressBook(company="Fax Co")
            db.session.add(ab)
            db.session.commit()

            contact = AddressBookFax(
                address_book_id=ab.id, fax_number="+1234567890"
            )
            db.session.add(contact)
            db.session.commit()
            assert contact.id is not None
            assert contact.fax_number == "+1234567890"

    def test_fax_contact_optional_fields(self, app):
        with app.app_context():
            ab = AddressBook(company="Opt Co")
            db.session.add(ab)
            db.session.commit()

            contact = AddressBookFax(
                address_book_id=ab.id,
                fax_number="+9876543210",
                email="test@test.com",
                description="main",
                to_person="John",
                to_location="Seoul",
                to_voicenumber="+821012345678",
            )
            db.session.add(contact)
            db.session.commit()
            assert contact.email == "test@test.com"
            assert contact.description == "main"
            assert contact.to_person == "John"

    def test_fax_contact_required_fax_number(self, app):
        with app.app_context():
            ab = AddressBook(company="Req Co")
            db.session.add(ab)
            db.session.commit()

            contact = AddressBookFax(address_book_id=ab.id, fax_number="1234")
            db.session.add(contact)
            db.session.commit()
            assert contact.id is not None


class TestAddressBookEmailModel:
    def test_create_email_contact(self, app):
        with app.app_context():
            ab = AddressBook(company="Email Co")
            db.session.add(ab)
            db.session.commit()

            contact = AddressBookEmail(
                address_book_id=ab.id,
                contact_name="Alice",
                contact_email="alice@test.com",
            )
            db.session.add(contact)
            db.session.commit()
            assert contact.id is not None
            assert contact.contact_email == "alice@test.com"

    def test_email_contact_required_email(self, app):
        with app.app_context():
            ab = AddressBook(company="Req Co")
            db.session.add(ab)
            db.session.commit()

            contact = AddressBookEmail(
                address_book_id=ab.id, contact_email="req@test.com"
            )
            db.session.add(contact)
            db.session.commit()
            assert contact.id is not None

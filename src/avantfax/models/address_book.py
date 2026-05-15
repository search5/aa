from avantfax.extensions import db


class AddressBook(db.Model):
    __tablename__ = "address_book"

    id = db.Column(db.Integer, primary_key=True)
    company = db.Column(db.String(255))


class AddressBookFax(db.Model):
    __tablename__ = "address_book_faxes"

    id = db.Column(db.Integer, primary_key=True)
    address_book_id = db.Column(
        db.Integer, db.ForeignKey("address_book.id"), nullable=False
    )
    fax_number = db.Column(db.String(20), nullable=False)
    email = db.Column(db.String(100))
    description = db.Column(db.String(30))
    to_person = db.Column(db.String(150))
    to_location = db.Column(db.String(150))
    to_voicenumber = db.Column(db.String(150))
    category_id = db.Column(db.Integer, db.ForeignKey("fax_categories.id"))
    fax_from = db.Column(db.Integer)
    fax_to = db.Column(db.Integer)
    printer = db.Column(db.String(100))


class AddressBookEmail(db.Model):
    __tablename__ = "address_book_emails"

    id = db.Column(db.Integer, primary_key=True)
    address_book_id = db.Column(
        db.Integer, db.ForeignKey("address_book.id"), nullable=False
    )
    contact_name = db.Column(db.String(255))
    contact_email = db.Column(db.String(255), nullable=False)

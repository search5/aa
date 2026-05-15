from avantfax.extensions import db


class CoverPage(db.Model):
    __tablename__ = "cover_pages"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(64), nullable=False)
    file = db.Column(db.String(255), nullable=False)

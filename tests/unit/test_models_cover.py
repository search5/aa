from avantfax.extensions import db
from avantfax.models.cover import CoverPage


class TestCoverPageModel:
    def test_create_cover_page(self, app):
        with app.app_context():
            cp = CoverPage(title="Standard", file="standard.ps")
            db.session.add(cp)
            db.session.commit()
            assert cp.id is not None
            assert cp.title == "Standard"

    def test_cover_page_required_fields(self, app):
        with app.app_context():
            cp = CoverPage(title="Simple", file="simple.ps")
            db.session.add(cp)
            db.session.commit()
            assert cp.id is not None

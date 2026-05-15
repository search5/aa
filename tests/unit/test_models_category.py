from avantfax.extensions import db
from avantfax.models.category import FaxCategory


class TestFaxCategoryModel:
    def test_create_category(self, app):
        with app.app_context():
            cat = FaxCategory(name="General")
            db.session.add(cat)
            db.session.commit()
            assert cat.id is not None
            assert cat.name == "General"

    def test_category_nullable_name(self, app):
        with app.app_context():
            cat = FaxCategory()
            db.session.add(cat)
            db.session.commit()
            assert cat.id is not None

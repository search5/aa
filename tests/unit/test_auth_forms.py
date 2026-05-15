from avantfax.auth.forms import LoginForm, ChangePasswordForm, ForgotForm


class TestLoginForm:
    def test_login_form_valid(self, app):
        with app.test_request_context():
            form = LoginForm(
                data={"username": "testuser", "password": "testpass123"}
            )
            assert form.validate() is True

    def test_login_form_missing_username(self, app):
        with app.test_request_context():
            form = LoginForm(data={"password": "testpass123"})
            assert form.validate() is False

    def test_login_form_missing_password(self, app):
        with app.test_request_context():
            form = LoginForm(data={"username": "testuser"})
            assert form.validate() is False

    def test_login_form_short_password(self, app):
        with app.test_request_context():
            form = LoginForm(data={"username": "testuser", "password": "short"})
            assert form.validate() is False


class TestChangePasswordForm:
    def test_change_password_valid(self, app):
        with app.test_request_context():
            form = ChangePasswordForm(
                data={
                    "current_password": "oldpass123",
                    "new_password": "newpass123",
                    "confirm_password": "newpass123",
                }
            )
            assert form.validate() is True

    def test_change_password_short_new(self, app):
        with app.test_request_context():
            form = ChangePasswordForm(
                data={
                    "current_password": "oldpass",
                    "new_password": "short",
                    "confirm_password": "short",
                }
            )
            assert form.validate() is False


class TestForgotForm:
    def test_forgot_form_valid(self, app):
        with app.test_request_context():
            form = ForgotForm(data={"email": "user@test.com"})
            assert form.validate() is True

    def test_forgot_form_invalid_email(self, app):
        with app.test_request_context():
            form = ForgotForm(data={"email": "not-an-email"})
            assert form.validate() is False

    def test_forgot_form_missing_email(self, app):
        with app.test_request_context():
            form = ForgotForm(data={})
            assert form.validate() is False

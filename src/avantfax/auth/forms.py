from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField
from wtforms.validators import DataRequired, Email, Length


class LoginForm(FlaskForm):
    username = StringField(
        "Username", validators=[DataRequired(), Length(min=1, max=40)]
    )
    password = PasswordField(
        "Password", validators=[DataRequired(), Length(min=8, max=255)]
    )
    submit = SubmitField("Log In")


class ChangePasswordForm(FlaskForm):
    current_password = PasswordField(
        "Current Password", validators=[DataRequired()]
    )
    new_password = PasswordField(
        "New Password",
        validators=[DataRequired(), Length(min=8, max=255)],
    )
    confirm_password = PasswordField(
        "Confirm Password",
        validators=[DataRequired()],
    )
    submit = SubmitField("Change Password")


class ForgotForm(FlaskForm):
    email = StringField(
        "Email", validators=[DataRequired(), Email(), Length(max=99)]
    )
    submit = SubmitField("Send Reset Link")

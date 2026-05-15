from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, BooleanField, SelectField, SubmitField
from wtforms.validators import DataRequired, Email, Length


class UserCreateForm(FlaskForm):
    username = StringField(
        "Username", validators=[DataRequired(), Length(min=1, max=40)]
    )
    password = PasswordField(
        "Password", validators=[DataRequired(), Length(min=8, max=255)]
    )
    email = StringField(
        "Email", validators=[DataRequired(), Email(), Length(max=99)]
    )
    is_admin = BooleanField("Admin")
    submit = SubmitField("Create User")


class ModemForm(FlaskForm):
    device = StringField("Device", validators=[DataRequired()])
    alias = StringField("Alias")
    contact = StringField("Contact")
    printer = StringField("Printer")
    submit = SubmitField("Save")

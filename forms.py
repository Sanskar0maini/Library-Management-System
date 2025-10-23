from flask_wtf import FlaskForm
from wtforms import StringField,PasswordField,EmailField,SubmitField,SelectField,DateField,IntegerField
from wtforms.validators import DataRequired,Email,Length
from datetime import date

class LoginForm(FlaskForm):
    user = StringField("Name", validators=[DataRequired()])
    password = PasswordField("Password", validators=[DataRequired()])
    submit=SubmitField("Submit")

class AddManagerForm(FlaskForm):
    name = StringField("Name", validators=[DataRequired()])
    password = PasswordField("Password", validators=[DataRequired()])
    role = SelectField("Role", choices=[('admin', 'Admin'), ('add_member', 'Add Member'), ('issue', 'Issue'), ('return', 'Return')], validators=[DataRequired()])
    submit = SubmitField("Create Manager")


class AddUsers(FlaskForm):
    user=StringField("Username:",validators=[DataRequired()])
    email=EmailField("Email:",validators=[DataRequired(),Email()])
    contact=StringField("Contact No:",validators=[DataRequired(),Length(min=10)])
    submit=SubmitField("Submit")

class EditUsers(FlaskForm):
    name=StringField("Username:",validators=[DataRequired()])
    email=EmailField("Email:",validators=[DataRequired(),Email()])
    contact=StringField("Contact No:",validators=[DataRequired(),Length(min=10)])
    submit=SubmitField("Submit")
    cancel=SubmitField("Cancel")

class AddBooks(FlaskForm):
    name=StringField("Name:",validators=[DataRequired()])
    author=StringField("Author Name:",validators=[DataRequired()])
    genre=StringField("Genre:",validators=[DataRequired()],render_kw={"list": "genre_list", "autocomplete": "off"})
    quantity=StringField("Quantity:",validators=[DataRequired()])
    submit=SubmitField("Submit")

class EditBooks(FlaskForm):
    name=StringField("Name:",validators=[DataRequired()])
    author=StringField("Author Name:",validators=[DataRequired()])
    genre=StringField("Genre:",validators=[DataRequired()],render_kw={"list": "genre_list", "autocomplete": "off"})
    submit=SubmitField("Submit")
    cancel=SubmitField("Cancel")

class AddMagazines(FlaskForm):
    name=StringField("Name:",validators=[DataRequired()])
    edition=StringField("Edition:",validators=[DataRequired()])
    quantity=StringField("Quantity:",validators=[DataRequired()])
    submit=SubmitField("Submit")

class EditMagazines(FlaskForm):
    name=StringField("Name:",validators=[DataRequired()])
    edition=StringField("Edition:",validators=[DataRequired()])
    submit=SubmitField("Submit")
    cancel=SubmitField("Cancel")

class AddNewspapers(FlaskForm):
    name=StringField("Name:",validators=[DataRequired()])
    date=DateField("Date:",default=date.today,format="%Y-%m-%d",validators=[DataRequired()])
    quantity=StringField("Quantity:",validators=[DataRequired()])
    submit=SubmitField("Submit")

class EditNewspapers(FlaskForm):
    name=StringField("Name:",validators=[DataRequired()])
    date=DateField("Date:",default=date.today,format="%Y-%m-%d",validators=[DataRequired()])
    submit=SubmitField("Submit")
    cancel=SubmitField("Cancel")

class Issue(FlaskForm):
    user_id=SelectField("Username:",coerce=int,choices=[],validators=[DataRequired()])
    item_type=SelectField("Item Type:",choices=[("books","Books"),
                                                ("newspapers","Newspapers"),
                                                ("magazines","Magazines")],validators=[DataRequired()])
    item=SelectField("Item Name:",choices=[],coerce=int,validators=[DataRequired()],validate_choice=False)
    issue_date=DateField("Issued Date:",default=date.today,format="%Y-%m-%d",validators=[DataRequired()])
    issue_status=StringField("Issue status:",default="Issued")

    submit=SubmitField("Add Issue")

class Return(FlaskForm):
    return_date=DateField("Return Date:",format="%Y-%m-%d",validators=[DataRequired()])
    return_status=StringField("Return status:",default="Pending")
    submit=SubmitField("Take")

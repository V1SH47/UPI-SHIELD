"""Typed WTForms used by authentication and transaction routes."""

from __future__ import annotations

from flask_wtf import FlaskForm
from wtforms import DecimalField, EmailField, IntegerField, PasswordField, SelectChoice, SelectField, StringField, SubmitField
from wtforms.validators import DataRequired, Email, EqualTo, Length, NumberRange


class RegistrationForm(FlaskForm):
    username = StringField("Username", validators=[DataRequired(), Length(min=3, max=80)])
    email = EmailField("Email", validators=[DataRequired(), Email(), Length(max=254)])
    password = PasswordField("Password", validators=[DataRequired(), Length(min=10, max=128)])
    confirm_password = PasswordField("Confirm password", validators=[DataRequired(), EqualTo("password")])
    submit = SubmitField("Create account")


class LoginForm(FlaskForm):
    email = EmailField("Email", validators=[DataRequired(), Email()])
    password = PasswordField("Password", validators=[DataRequired(), Length(max=128)])
    submit = SubmitField("Sign in")


class TransactionForm(FlaskForm):
    step = IntegerField("PaySim simulation hour", validators=[DataRequired(), NumberRange(min=1, max=743)])
    transaction_type = SelectField(
        "Transaction type",
        choices=[
            SelectChoice("CASH_IN", "CASH-IN"),
            SelectChoice("CASH_OUT", "CASH-OUT"),
            SelectChoice("DEBIT"),
            SelectChoice("PAYMENT"),
            SelectChoice("TRANSFER"),
        ],
        validators=[DataRequired()],
    )
    amount = DecimalField("Amount (dataset currency is unspecified)", places=2, validators=[DataRequired(), NumberRange(min=0)])
    submit = SubmitField("Analyze transaction")


class HistoryFilterForm(FlaskForm):
    query = StringField("Search transaction ID", validators=[Length(max=32)])
    transaction_type = SelectField(
        "Type",
        choices=[
            SelectChoice("", "All types"),
            SelectChoice("CASH_IN", "CASH-IN"),
            SelectChoice("CASH_OUT", "CASH-OUT"),
            SelectChoice("DEBIT"),
            SelectChoice("PAYMENT"),
            SelectChoice("TRANSFER"),
        ],
        default="",
    )
    status = SelectField(
        "Prediction",
        choices=[
            SelectChoice("", "All predictions"),
            SelectChoice("0", "Legitimate"),
            SelectChoice("1", "Suspicious"),
        ],
        default="",
    )
    submit = SubmitField("Apply")


class EmptyPostForm(FlaskForm):
    submit = SubmitField("Submit")

from flask_wtf import FlaskForm
from wtforms import StringField, FloatField, SelectField, TextAreaField, DateField, SubmitField
from wtforms.validators import DataRequired, Length, NumberRange
from datetime import date

# Define the category choices
EXPENSE_CATEGORIES = [
    ('Food', 'Food'),
    ('Travel', 'Travel'),
    ('Shopping', 'Shopping'),
    ('Bills', 'Bills'),
    ('Entertainment', 'Entertainment'),
    ('Health', 'Health'),
    ('Education', 'Education'),
    ('Other', 'Other')
]

INCOME_CATEGORIES = [
    ('Salary', 'Salary'),
    ('Investments', 'Investments'),
    ('Freelance', 'Freelance'),
    ('Gifts', 'Gifts'),
    ('Other', 'Other')
]

PAYMENT_METHODS = [
    ('Cash', 'Cash'),
    ('Debit Card', 'Debit Card'),
    ('Credit Card', 'Credit Card'),
    ('Bank Transfer', 'Bank Transfer'),
    ('UPI', 'UPI'),
    ('Other', 'Other')
]


class ExpenseForm(FlaskForm):
    """
    Form for adding or editing an Expense.
    Includes validation: fields must be filled out and amounts must be positive.
    """
    title = StringField('Title', validators=[
        DataRequired(message="Title is required."),
        Length(max=150, message="Title must be under 150 characters.")
    ])
    amount = FloatField('Amount ($)', validators=[
        DataRequired(message="Amount is required and must be a number."),
        NumberRange(min=0.01, message="Amount must be positive (greater than 0).")
    ])
    category = SelectField('Category', choices=EXPENSE_CATEGORIES, validators=[
        DataRequired(message="Category is required.")
    ])
    date = DateField('Date', default=date.today, validators=[
        DataRequired(message="Date is required.")
    ])
    payment_method = SelectField('Payment Method', choices=PAYMENT_METHODS, validators=[
        DataRequired(message="Payment method is required.")
    ])
    notes = TextAreaField('Notes', validators=[
        Length(max=500, message="Notes must be under 500 characters.")
    ])
    submit = SubmitField('Save Expense')


class IncomeForm(FlaskForm):
    """
    Form for adding or editing Income.
    Includes validation: fields must be filled out and amounts must be positive.
    """
    title = StringField('Title', validators=[
        DataRequired(message="Title is required."),
        Length(max=150, message="Title must be under 150 characters.")
    ])
    amount = FloatField('Amount ($)', validators=[
        DataRequired(message="Amount is required and must be a number."),
        NumberRange(min=0.01, message="Amount must be positive (greater than 0).")
    ])
    category = SelectField('Category', choices=INCOME_CATEGORIES, validators=[
        DataRequired(message="Category is required.")
    ])
    date = DateField('Date', default=date.today, validators=[
        DataRequired(message="Date is required.")
    ])
    notes = TextAreaField('Notes', validators=[
        Length(max=500, message="Notes must be under 500 characters.")
    ])
    submit = SubmitField('Save Income')

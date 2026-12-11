"""
validation.py - shared validation helpers. Everyone can use these
in their own window (products, invoices, invoice items).

Every check returns True/False so it's easy to build an error list:

    errors = []
    if is_empty(name):
        errors.append("Name is required")
"""

import re
from datetime import datetime

# Same email regex idea as in Lesson 5
EMAIL_REGEX = re.compile(r'([A-Za-z0-9]+[._-])*[A-Za-z0-9]+@[A-Za-z0-9-]+(\.[A-Za-z]{2,})+')

# Hungarian tax number: 8 digits - 1 digit - 2 digits  (e.g. 12345678-2-09)
TAX_NUMBER_REGEX = re.compile(r'\d{8}-\d-\d{2}')

# Phone: digits, spaces, +, -, ( )  and at least 6 digits
PHONE_REGEX = re.compile(r'[+\d][\d\s\-()]{5,}')


def is_empty(value):
    return value is None or str(value).strip() == "" or str(value).lower() == "nan"


def is_valid_email(value):
    return re.fullmatch(EMAIL_REGEX, str(value).strip()) is not None


def is_valid_tax_number(value):
    return re.fullmatch(TAX_NUMBER_REGEX, str(value).strip()) is not None


def is_valid_phone(value):
    return re.fullmatch(PHONE_REGEX, str(value).strip()) is not None


def is_number(value):
    """True for 12, 12.5, '12,5' is NOT accepted (use a dot)."""
    try:
        float(str(value).strip())
        return True
    except ValueError:
        return False


def is_positive_number(value):
    return is_number(value) and float(value) >= 0


def is_positive_int(value):
    s = str(value).strip()
    if s.endswith(".0"):          # Excel often turns 5 into 5.0
        s = s[:-2]
    return s.isdigit() and int(s) > 0


def is_valid_date(value):
    """Dates are stored as YYYY-MM-DD text."""
    try:
        datetime.strptime(str(value).strip()[:10], "%Y-%m-%d")
        return True
    except ValueError:
        return False


def check_columns(df_columns, expected_columns):
    """Used when importing a file. Returns a list of error messages
    if columns are missing or there are extra ones."""
    found = [str(c).strip() for c in df_columns]
    missing = [c for c in expected_columns if c not in found]
    extra = [c for c in found if c not in expected_columns and c != "id"]
    errors = []
    if missing:
        errors.append("Missing column(s): " + ", ".join(missing))
    if extra:
        errors.append("Unknown extra column(s): " + ", ".join(extra))
    return errors

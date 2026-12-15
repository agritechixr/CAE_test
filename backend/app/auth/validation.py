"""Normalising and validating signup/login input."""
import re
import unicodedata

EMAIL_RE = re.compile(r"^[^@\s,;\"']+@[^@\s,;\"']+\.[A-Za-z]{2,}$")
INDIAN_MOBILE_RE = re.compile(r"^[6-9]\d{9}$")
NAME_PUNCTUATION = set(" .'-")


def normalize_email(value: str) -> str:
    email = value.strip().lower()
    # A leading = + - @ would make Excel treat the CSV cell as a formula.
    if len(email) > 254 or not EMAIL_RE.match(email) or email[0] in "=+-@":
        raise ValueError("Enter a valid email address.")
    return email


def normalize_phone(value: str) -> str:
    """Return a 10-digit Indian mobile number; accepts +91 / 91 / 0 prefixes and spaces or dashes."""
    digits = re.sub(r"[\s\-()]", "", value.strip())
    if digits.startswith("+91"):
        digits = digits[3:]
    elif len(digits) == 12 and digits.startswith("91"):
        digits = digits[2:]
    elif len(digits) == 11 and digits.startswith("0"):
        digits = digits[1:]
    if not INDIAN_MOBILE_RE.match(digits):
        raise ValueError("Enter a valid 10-digit Indian mobile number.")
    return digits


def normalize_name(value: str) -> str:
    """Letters in any script (including Devanagari), spaces and . ' - only.

    Rejecting other symbols also stops spreadsheet formula injection
    (a name like =HYPERLINK(...)) when the users CSV is opened in Excel.
    """
    name = " ".join(value.split())
    if not 2 <= len(name) <= 100:
        raise ValueError("Name must be 2 to 100 characters.")
    if not name[0].isalpha():
        raise ValueError("Name must start with a letter.")
    for ch in name:
        if not (ch.isalpha() or ch in NAME_PUNCTUATION or unicodedata.category(ch).startswith("M")):
            raise ValueError("Name can contain only letters, spaces, dots, apostrophes and hyphens.")
    return name


def validate_password(value: str) -> str:
    if not 8 <= len(value) <= 128:
        raise ValueError("Password must be 8 to 128 characters.")
    if not (any(c.isalpha() for c in value) and any(c.isdigit() for c in value)):
        raise ValueError("Password must contain at least one letter and one number.")
    return value


def parse_identifier(value: str) -> tuple[str, str]:
    """('email', normalised) or ('phone', normalised) for a login identifier."""
    if "@" in value:
        return "email", normalize_email(value)
    try:
        return "phone", normalize_phone(value)
    except ValueError:
        raise ValueError("Enter your registered email or 10-digit mobile number.") from None


def mask_destination(kind: str, value: str) -> str:
    if kind == "email":
        local, domain = value.split("@", 1)
        return f"{local[0]}{'*' * max(len(local) - 1, 1)}@{domain}"
    return f"{'*' * 6}{value[-4:]}"

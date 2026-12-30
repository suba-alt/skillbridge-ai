import re
from datetime import date
from urllib.parse import urlparse


EMAIL_PATTERN = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")


def clean_string(value, max_length=None):
    if not isinstance(value, str):
        return None
    value = value.strip()
    if not value:
        return None
    if max_length is not None and len(value) > max_length:
        return None
    return value


def valid_email(value):
    if not isinstance(value, str):
        return False
    value = value.strip()
    return len(value) <= 150 and EMAIL_PATTERN.fullmatch(value) is not None


def positive_integer(value):
    if isinstance(value, bool):
        return None
    try:
        value = int(value)
    except (TypeError, ValueError):
        return None
    return value if value > 0 else None


def valid_iso_date(value):
    if value is None or value == "":
        return True
    if not isinstance(value, str):
        return False
    try:
        date.fromisoformat(value)
        return True
    except ValueError:
        return False


def valid_http_url(value):
    if value is None or value == "":
        return True
    if not isinstance(value, str) or len(value) > 500:
        return False
    parsed = urlparse(value.strip())
    return parsed.scheme in ("http", "https") and bool(parsed.netloc)

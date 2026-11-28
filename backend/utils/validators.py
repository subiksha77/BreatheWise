import re
from typing import Iterable, Optional, Tuple

EMAIL_REGEX = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")


def sanitize_text(value: Optional[str], max_length: int = 255) -> str:
    if value is None:
        return ""
    cleaned = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", str(value)).strip()
    return cleaned[:max_length]


def validate_email(email: Optional[str]) -> Tuple[bool, str]:
    cleaned = sanitize_text(email, max_length=180).lower()
    if not cleaned:
        return False, "Email address is required."
    if not EMAIL_REGEX.match(cleaned):
        return False, "Please enter a valid email address."
    return True, cleaned


def validate_password(password: Optional[str]) -> Tuple[bool, str]:
    if not password or not isinstance(password, str):
        return False, "Password is required."
    if len(password) < 8:
        return False, "Password must be at least 8 characters long."
    if len(password) > 128:
        return False, "Password must not exceed 128 characters."
    if not re.search(r"[A-Za-z]", password) or not re.search(r"\d", password):
        return False, "Password must include at least one letter and one number."
    return True, ""


def validate_coordinates(lat, lon) -> Tuple[bool, Optional[Tuple[float, float]], str]:
    try:
        lat_f = float(lat)
        lon_f = float(lon)
    except (TypeError, ValueError):
        return False, None, "Latitude and longitude must be valid numeric coordinates."
    if not (-90.0 <= lat_f <= 90.0):
        return False, None, "Latitude must be between -90 and 90."
    if not (-180.0 <= lon_f <= 180.0):
        return False, None, "Longitude must be between -180 and 180."
    return True, (round(lat_f, 6), round(lon_f, 6)), ""


def validate_enum(value: Optional[str], allowed: Iterable[str], field_name: str) -> Tuple[bool, str]:
    allowed_set = set(allowed)
    if value not in allowed_set:
        return False, f"Invalid {field_name}. Allowed values: {', '.join(sorted(allowed_set))}."
    return True, ""

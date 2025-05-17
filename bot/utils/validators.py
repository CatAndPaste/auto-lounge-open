import re
from datetime import datetime

VIN_PATTERN = re.compile(
    r'^(?:[A-HJ-NPR-Z0-9]{12}|[A-HJ-NPR-Z0-9]{17})$',
    re.I
)


def is_valid_vin(vin: str) -> bool:
    return bool(VIN_PATTERN.fullmatch(vin.strip()))


def is_valid_year(text: str) -> bool:
    return text.isdigit() and 1800 <= int(text) <= 2100


def is_valid_phone(text: str) -> bool:
    return bool(re.fullmatch(r"\+?\d[\d\s\-()]{7,16}", text))

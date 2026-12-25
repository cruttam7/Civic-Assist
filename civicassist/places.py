"""Australian states and postcodes."""

from __future__ import annotations

import re

NAMES = {
    "south australia": "SA",
    "new south wales": "NSW",
    "victoria": "VIC",
    "queensland": "QLD",
    "western australia": "WA",
    "tasmania": "TAS",
    "northern territory": "NT",
    "australian capital territory": "ACT",
    "adelaide": "SA",
    "sydney": "NSW",
    "melbourne": "VIC",
    "brisbane": "QLD",
    "perth": "WA",
    "hobart": "TAS",
    "darwin": "NT",
    "canberra": "ACT",
}
STATES = ("ACT", "NSW", "NT", "QLD", "SA", "TAS", "VIC", "WA")

# Smaller ranges first: ACT postcodes sit inside the NSW range.
_RANGES = (
    (200, 299, "ACT"),
    (2600, 2618, "ACT"),
    (2900, 2920, "ACT"),
    (800, 999, "NT"),
    (1000, 2999, "NSW"),
    (3000, 3999, "VIC"),
    (4000, 4999, "QLD"),
    (5000, 5999, "SA"),
    (6000, 6999, "WA"),
    (7000, 7999, "TAS"),
    (8000, 8999, "VIC"),
    (9000, 9999, "QLD"),
)


def state_from_postcode(postcode: str) -> str | None:
    if not re.fullmatch(r"[0-9]{4}", postcode):
        return None
    number = int(postcode)
    return next((state for low, high, state in _RANGES if low <= number <= high), None)


def state_in(text: str) -> str | None:
    """A state named in a sentence, as a name, a capital-letter code or a postcode."""
    lower = text.lower()
    for name, state in NAMES.items():
        if re.search(rf"\b{name}\b", lower):
            return state
    # Codes must be capitals, or "act now" would mean Canberra.
    for state in STATES:
        if re.search(rf"\b{state}\b", text):
            return state
    # "5038" alone is not enough, because it could be a year or an amount.
    found = re.search(r"\bpostcode\s*:?\s*(\d{4})\b", lower)
    return state_from_postcode(found.group(1)) if found else None

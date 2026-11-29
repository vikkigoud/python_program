"""Data model + defensive validation for one survey response."""
from __future__ import annotations

import math
from dataclasses import dataclass, asdict
from datetime import date, datetime

DEPARTMENTS = ["Computer Science", "Engineering", "Business", "Arts",
               "Science", "Medicine", "Law", "Other"]
RECOMMEND = ["Yes", "No", "Maybe"]
FIELDS = ["id", "date", "age", "year", "department", "sleep_hours",
          "stress_level", "satisfaction", "recommend", "comment"]

# field -> (min, max, must_be_whole_number)
LIMITS = {
    "age": (16, 60, True),
    "year": (1, 5, True),
    "sleep_hours": (0, 16, False),
    "stress_level": (1, 10, True),
    "satisfaction": (1, 5, True),
}
DATE_FORMATS = ("%Y-%m-%d", "%d/%m/%Y", "%m/%d/%Y", "%d-%m-%Y", "%Y/%m/%d")
MAX_COMMENT = 300
_BLANK = {"", "nan", "none", "null", "n/a", "na"}


@dataclass
class Response:
    id: int
    date: str
    age: int
    year: int
    department: str
    sleep_hours: float
    stress_level: int
    satisfaction: int
    recommend: str
    comment: str = ""

    def to_dict(self) -> dict:
        return asdict(self)


def _number(raw, name: str, errors: list[str]):
    lo, hi, whole = LIMITS[name]
    text = "" if raw is None else str(raw).strip()
    label = name.replace("_", " ")
    if text.lower() in _BLANK:
        errors.append(f"{label}: a value is required")
        return None
    try:
        num = float(text)
    except ValueError:
        errors.append(f"{label}: '{text}' is not a number")
        return None
    if not math.isfinite(num):
        errors.append(f"{label}: '{text}' is not a valid number")
        return None
    if whole and num != int(num):
        errors.append(f"{label}: must be a whole number (got {text})")
        return None
    if not lo <= num <= hi:
        errors.append(f"{label}: {text} is out of range ({lo}-{hi})")
        return None
    return int(num) if whole else round(num, 1)


def _parse_date(raw, errors: list[str]):
    if isinstance(raw, (date, datetime)):
        d = raw.date() if isinstance(raw, datetime) else raw
    else:
        text = "" if raw is None else str(raw).strip()
        if text.lower() in _BLANK:
            errors.append("date: a value is required")
            return None
        d = None
        for fmt in DATE_FORMATS:
            try:
                d = datetime.strptime(text, fmt).date()
                break
            except ValueError:
                continue
        if d is None:
            errors.append(f"date: '{text}' is not a recognised date (use YYYY-MM-DD)")
            return None
    if d > date.today():
        errors.append(f"date: {d.isoformat()} is in the future")
        return None
    return d.isoformat()


def _choice(raw, options: list[str], name: str, errors: list[str], aliases=None):
    text = "" if raw is None else str(raw).strip()
    if text.lower() in _BLANK:
        errors.append(f"{name}: a value is required")
        return None
    lookup = {o.lower(): o for o in options}
    lookup.update(aliases or {})
    if text.lower() in lookup:
        return lookup[text.lower()]
    errors.append(f"{name}: '{text}' is not one of {', '.join(options)}")
    return None


def validate_record(raw: dict) -> tuple[Response | None, list[str]]:
    """Validate + normalise a raw dict. Returns (Response | None, errors)."""
    errors: list[str] = []
    rec_date = _parse_date(raw.get("date"), errors)
    age = _number(raw.get("age"), "age", errors)
    year = _number(raw.get("year"), "year", errors)
    dept = _choice(raw.get("department"), DEPARTMENTS, "department", errors)
    sleep = _number(raw.get("sleep_hours"), "sleep_hours", errors)
    stress = _number(raw.get("stress_level"), "stress_level", errors)
    sat = _number(raw.get("satisfaction"), "satisfaction", errors)
    rec = _choice(raw.get("recommend"), RECOMMEND, "recommend", errors,
                  aliases={"y": "Yes", "n": "No", "m": "Maybe"})
    comment = " ".join(str(raw.get("comment") or "").split())
    if comment.lower() in _BLANK:
        comment = ""
    if len(comment) > MAX_COMMENT:
        errors.append(f"comment: too long ({len(comment)} > {MAX_COMMENT} characters)")
    if errors:
        return None, errors
    try:
        rid = int(float(raw.get("id") or 0))
    except (TypeError, ValueError):
        rid = 0
    return Response(rid, rec_date, age, year, dept, sleep, stress, sat, rec, comment), []

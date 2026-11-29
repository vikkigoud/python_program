"""Local persistence (JSON primary, CSV import/export) + audit log."""
from __future__ import annotations

import csv
import io
import json
import os
from datetime import datetime
from pathlib import Path

from .models import FIELDS, validate_record

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
JSON_PATH = DATA_DIR / "survey_data.json"
SAMPLE_JSON = DATA_DIR / "sample_survey.json"
AUDIT_PATH = DATA_DIR / "audit_log.txt"


def _read_json_list(path: Path) -> list[dict]:
    with open(path, "r", encoding="utf-8") as fh:
        data = json.load(fh)
    if not isinstance(data, list):
        raise ValueError("JSON root must be a list of records")
    return data


def _sanitise(rows: list[dict]) -> tuple[list[dict], int]:
    """Keep only rows that pass validation; make ids unique."""
    out, dropped, used = [], 0, set()
    for row in rows:
        rec, errs = validate_record(row if isinstance(row, dict) else {})
        if errs:
            dropped += 1
            continue
        d = rec.to_dict()
        if d["id"] <= 0 or d["id"] in used:
            d["id"] = max(used, default=0) + 1
        used.add(d["id"])
        out.append(d)
    return out, dropped


def load_records(path: Path = JSON_PATH) -> tuple[list[dict], str]:
    """Load records; recover gracefully from missing/corrupt files."""
    try:
        records, dropped = _sanitise(_read_json_list(path))
        msg = f"Loaded {len(records)} records."
        if dropped:
            msg += f" Skipped {dropped} invalid stored record(s)."
        return records, msg
    except FileNotFoundError:
        note = "No saved data found - started from the sample dataset."
    except (json.JSONDecodeError, ValueError, UnicodeDecodeError):
        backup = path.with_suffix(".corrupt.bak")
        try:
            os.replace(path, backup)
        except OSError:
            pass
        note = f"Saved file was corrupted (backed up as {backup.name}) - restored sample dataset."
    try:
        records, _ = _sanitise(_read_json_list(SAMPLE_JSON))
    except (OSError, ValueError):
        records = []
        note = "Started with an empty dataset."
    save_records(records, path)
    return records, note


def save_records(records: list[dict], path: Path = JSON_PATH) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(records, fh, indent=2, ensure_ascii=False)
    os.replace(tmp, path)  # atomic: never leaves a half-written file


def next_id(records: list[dict]) -> int:
    return max((r["id"] for r in records), default=0) + 1


def records_to_csv(records: list[dict]) -> str:
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=FIELDS, extrasaction="ignore")
    writer.writeheader()
    writer.writerows(records)
    return buf.getvalue()


def parse_csv_import(text: str) -> tuple[list[dict], list[dict]]:
    """Row-by-row import. Returns (valid_rows, error_log)."""
    valid, errors = [], []
    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames:
        return [], [{"row": 0, "problem": "File is empty or has no header row"}]
    headers = {h.strip().lower() for h in reader.fieldnames if h}
    missing = [f for f in FIELDS if f not in headers and f not in ("id", "comment")]
    if missing:
        return [], [{"row": 0, "problem": f"Missing required column(s): {', '.join(missing)}"}]
    for line_no, row in enumerate(reader, start=2):  # header is line 1
        clean = {(k or "").strip().lower(): v for k, v in row.items()}
        rec, errs = validate_record(clean)
        if errs:
            errors.append({"row": line_no, "problem": "; ".join(errs)})
        else:
            valid.append(rec.to_dict())
    return valid, errors


def log_action(action: str, path: Path = AUDIT_PATH) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(f"[{stamp}] {action}\n")


def read_audit(path: Path = AUDIT_PATH, last: int = 200) -> list[str]:
    try:
        with open(path, "r", encoding="utf-8") as fh:
            return fh.read().splitlines()[-last:]
    except FileNotFoundError:
        return []

"""Cleaning engine: normalise, de-duplicate and flag anomalies."""
from __future__ import annotations

from .models import validate_record

SLEEP_LOW, SLEEP_HIGH = 3, 12


def _dup_key(r: dict) -> tuple:
    return tuple(r[k] for k in ("date", "age", "year", "department", "sleep_hours",
                                "stress_level", "satisfaction", "recommend", "comment"))


def find_duplicates(records: list[dict]) -> list[int]:
    """IDs of records that duplicate an earlier record (same answers, different id)."""
    seen, dups = set(), []
    for r in records:
        key = _dup_key(r)
        if key in seen:
            dups.append(r["id"])
        seen.add(key)
    return dups


def anomaly_reason(r: dict) -> str | None:
    if r["sleep_hours"] <= SLEEP_LOW:
        return f"very low sleep ({r['sleep_hours']}h)"
    if r["sleep_hours"] >= SLEEP_HIGH:
        return f"unusually high sleep ({r['sleep_hours']}h)"
    if r["stress_level"] >= 9 and r["satisfaction"] == 5:
        return "contradictory: max satisfaction with extreme stress"
    if r["stress_level"] <= 2 and r["satisfaction"] == 1:
        return "contradictory: lowest satisfaction with minimal stress"
    return None


def find_anomalies(records: list[dict]) -> list[dict]:
    out = []
    for r in records:
        reason = anomaly_reason(r)
        if reason:
            out.append({"id": r["id"], "reason": reason})
    return out


def clean_dataset(records: list[dict], drop_anomalies: bool = False):
    """Return (cleaned_records, report). Does not mutate the input."""
    report = {"input": len(records), "invalid": [], "duplicates": [],
              "anomalies_flagged": [], "anomalies_dropped": [], "normalised": 0}
    cleaned = []
    for r in records:
        rec, errs = validate_record(r)
        if errs:
            report["invalid"].append({"id": r.get("id"), "problem": "; ".join(errs)})
            continue
        d = rec.to_dict()
        d["id"] = r["id"]
        if d != r:
            report["normalised"] += 1
        cleaned.append(d)

    dup_ids = set(find_duplicates(cleaned))
    report["duplicates"] = sorted(dup_ids)
    cleaned = [r for r in cleaned if r["id"] not in dup_ids]

    report["anomalies_flagged"] = find_anomalies(cleaned)
    if drop_anomalies:
        bad = {a["id"] for a in report["anomalies_flagged"]}
        report["anomalies_dropped"] = sorted(bad)
        cleaned = [r for r in cleaned if r["id"] not in bad]
    report["output"] = len(cleaned)
    return cleaned, report

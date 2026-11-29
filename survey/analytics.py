"""Search, summary statistics, trends and threshold warnings."""
from __future__ import annotations

import math
import statistics as st
from collections import Counter, defaultdict

from .cleaning import find_anomalies, find_duplicates


def search(records, keyword="", department=None, year=None, recommend=None,
           sat_range=(1, 5)):
    kw = keyword.strip().lower()
    out = []
    for r in records:
        if department and r["department"] != department:
            continue
        if year and r["year"] != year:
            continue
        if recommend and r["recommend"] != recommend:
            continue
        if not sat_range[0] <= r["satisfaction"] <= sat_range[1]:
            continue
        if kw and kw not in " ".join(str(v) for v in r.values()).lower():
            continue
        out.append(r)
    return out


def pearson(xs, ys):
    if len(xs) < 3:
        return None
    mx, my = st.fmean(xs), st.fmean(ys)
    sx = math.sqrt(sum((x - mx) ** 2 for x in xs))
    sy = math.sqrt(sum((y - my) ** 2 for y in ys))
    if sx == 0 or sy == 0:
        return None
    return sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / (sx * sy)


def summarize(records: list[dict]) -> dict:
    n = len(records)
    if n == 0:
        return {"total": 0, "satisfaction_counts": {i: 0 for i in range(1, 6)},
                "recommend_counts": {"Yes": 0, "Maybe": 0, "No": 0},
                "by_department": {}, "monthly_satisfaction": {}, "trends": []}
    sat = [r["satisfaction"] for r in records]
    stress = [r["stress_level"] for r in records]
    sleep = [r["sleep_hours"] for r in records]
    rec = Counter(r["recommend"] for r in records)

    by_dept = defaultdict(list)
    by_month = defaultdict(list)
    for r in records:
        by_dept[r["department"]].append(r)
        by_month[r["date"][:7]].append(r["satisfaction"])
    dept_stats = {
        d: {"count": len(rs),
            "avg_satisfaction": round(st.fmean(x["satisfaction"] for x in rs), 2),
            "avg_stress": round(st.fmean(x["stress_level"] for x in rs), 2),
            "avg_sleep": round(st.fmean(x["sleep_hours"] for x in rs), 2)}
        for d, rs in sorted(by_dept.items())}
    monthly = {m: round(st.fmean(v), 2) for m, v in sorted(by_month.items())}

    avg_sat, avg_stress = st.fmean(sat), st.fmean(stress)
    if avg_sat < 2.5 or avg_stress >= 8:
        status = "Critical"
    elif avg_sat >= 3.5 and avg_stress <= 6:
        status = "Healthy"
    else:
        status = "Needs attention"

    corr = pearson(sleep, stress)
    trends = []
    if corr is not None and abs(corr) >= 0.3:
        direction = "lower" if corr < 0 else "higher"
        trends.append(f"More sleep goes with {direction} stress (r = {corr:.2f}).")
    ranked = [(d, s["avg_satisfaction"]) for d, s in dept_stats.items() if s["count"] >= 2]
    if len(ranked) >= 2:
        best, worst = max(ranked, key=lambda x: x[1]), min(ranked, key=lambda x: x[1])
        trends.append(f"Most satisfied department: {best[0]} ({best[1]}/5); "
                      f"least satisfied: {worst[0]} ({worst[1]}/5).")
    if len(monthly) >= 2:
        months = list(monthly)
        delta = monthly[months[-1]] - monthly[months[-2]]
        word = "up" if delta > 0 else "down" if delta < 0 else "flat"
        trends.append(f"Satisfaction in {months[-1]} is {word} {abs(delta):.2f} vs {months[-2]}.")
    trends.append(f"{round(100 * rec['Yes'] / n)}% of respondents would recommend the "
                  f"student experience.")

    return {
        "total": n,
        "date_range": (min(r["date"] for r in records), max(r["date"] for r in records)),
        "avg_age": round(st.fmean(r["age"] for r in records), 1),
        "avg_sleep": round(st.fmean(sleep), 2),
        "avg_stress": round(avg_stress, 2),
        "avg_satisfaction": round(avg_sat, 2),
        "median_satisfaction": st.median(sat),
        "recommend_counts": {k: rec.get(k, 0) for k in ("Yes", "Maybe", "No")},
        "satisfaction_counts": {i: sat.count(i) for i in range(1, 6)},
        "by_department": dept_stats,
        "monthly_satisfaction": monthly,
        "sleep_stress_corr": corr,
        "status": status,
        "trends": trends,
    }


def warnings(records: list[dict]) -> list[tuple[str, str]]:
    """Threshold warning flags -> list of (level, message)."""
    n = len(records)
    out = []
    if n == 0:
        return [("info", "No data yet - add responses or import a CSV.")]
    low_sleep = sum(r["sleep_hours"] < 6 for r in records)
    high_stress = sum(r["stress_level"] >= 8 for r in records)
    unhappy = sum(r["satisfaction"] <= 2 for r in records)
    if high_stress / n >= 0.25:
        out.append(("critical", f"{high_stress} of {n} students ({100*high_stress//n}%) report stress of 8+/10."))
    if low_sleep / n >= 0.30:
        out.append(("warning", f"{low_sleep} of {n} students ({100*low_sleep//n}%) sleep under 6 hours."))
    if unhappy / n >= 0.25:
        out.append(("warning", f"{unhappy} of {n} students ({100*unhappy//n}%) rate satisfaction 1-2."))
    s = summarize(records)
    for dept, d in s["by_department"].items():
        if d["count"] >= 3 and d["avg_satisfaction"] < 2.5:
            out.append(("warning", f"{dept}: average satisfaction only {d['avg_satisfaction']}/5."))
    anomalies = find_anomalies(records)
    if anomalies:
        ids = ", ".join(str(a["id"]) for a in anomalies[:8])
        out.append(("warning", f"{len(anomalies)} anomalous entries flagged (IDs: {ids}"
                               f"{'...' if len(anomalies) > 8 else ''})."))
    dups = find_duplicates(records)
    if dups:
        out.append(("warning", f"{len(dups)} duplicate record(s) found - run Clean Data."))
    return out

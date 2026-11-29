"""Markdown / plain-text audit / CSV summary exports."""
from __future__ import annotations

import csv
import io
from datetime import datetime

from .analytics import summarize, warnings


def _now():
    return datetime.now().strftime("%Y-%m-%d %H:%M")


def markdown_report(records) -> str:
    s = summarize(records)
    if not s["total"]:
        return "# Survey Result Explorer - Executive Summary\n\nNo data available.\n"
    L = ["# Survey Result Explorer - Executive Summary",
         f"_Generated {_now()}_", "",
         f"**Status: {s['status']}**  |  Responses: **{s['total']}**  |  "
         f"Period: {s['date_range'][0]} to {s['date_range'][1]}", "",
         "## Key metrics", "",
         "| Metric | Value |", "|---|---|",
         f"| Average satisfaction | {s['avg_satisfaction']} / 5 |",
         f"| Average stress | {s['avg_stress']} / 10 |",
         f"| Average sleep | {s['avg_sleep']} h |",
         f"| Average age | {s['avg_age']} |", "",
         "## Would recommend", ""]
    L += [f"- {k}: {v}" for k, v in s["recommend_counts"].items()]
    L += ["", "## By department", "",
          "| Department | Responses | Satisfaction | Stress | Sleep (h) |", "|---|---|---|---|---|"]
    L += [f"| {d} | {v['count']} | {v['avg_satisfaction']} | {v['avg_stress']} | {v['avg_sleep']} |"
          for d, v in s["by_department"].items()]
    L += ["", "## Key trends", ""] + [f"- {t}" for t in s["trends"]]
    L += ["", "## Warnings", ""]
    w = warnings(records)
    L += [f"- **{lvl.upper()}**: {msg}" for lvl, msg in w] or ["- None"]
    return "\n".join(L) + "\n"


def text_audit_log(records, audit_lines=None) -> str:
    s = summarize(records)
    L = ["SURVEY RESULT EXPLORER - AUDIT LOG", f"Generated: {_now()}", "=" * 50,
         f"Total records : {s['total']}"]
    if s["total"]:
        L += [f"Status        : {s['status']}",
              f"Avg satisfaction: {s['avg_satisfaction']}/5, stress: {s['avg_stress']}/10, "
              f"sleep: {s['avg_sleep']}h", "", "WARNINGS"]
        L += [f"  [{lvl.upper()}] {msg}" for lvl, msg in warnings(records)] or ["  none"]
    L += ["", "ACTIVITY HISTORY (most recent 200)"]
    L += [f"  {line}" for line in (audit_lines or ["(no activity recorded)"])]
    return "\n".join(L) + "\n"


def csv_summary(records) -> str:
    s = summarize(records)
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["department", "responses", "avg_satisfaction", "avg_stress", "avg_sleep"])
    for d, v in s["by_department"].items():
        w.writerow([d, v["count"], v["avg_satisfaction"], v["avg_stress"], v["avg_sleep"]])
    if s["total"]:
        w.writerow(["ALL", s["total"], s["avg_satisfaction"], s["avg_stress"], s["avg_sleep"]])
    return buf.getvalue()

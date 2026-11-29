"""Matplotlib charts (Figure objects, so Streamlit and PNG export both work)."""
from __future__ import annotations

import io

from matplotlib.figure import Figure

from .analytics import summarize

BLUE, TEAL, AMBER, RED, GREY = "#3b6fd4", "#2a9d8f", "#e9a23b", "#d9534f", "#8a8f98"


def _fig(title):
    fig = Figure(figsize=(6, 3.6), dpi=110)
    ax = fig.subplots()
    ax.set_title(title, fontsize=11, fontweight="bold")
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    return fig, ax


def satisfaction_distribution(records):
    s = summarize(records)
    fig, ax = _fig("Satisfaction score distribution")
    counts = s["satisfaction_counts"]
    bars = ax.bar(list(counts), list(counts.values()),
                  color=[RED, AMBER, GREY, TEAL, BLUE])
    ax.bar_label(bars)
    ax.set_xlabel("Satisfaction (1 = low, 5 = high)")
    ax.set_ylabel("Responses")
    fig.tight_layout()
    return fig


def recommend_breakdown(records):
    s = summarize(records)
    fig, ax = _fig("Would recommend?")
    rc = s["recommend_counts"]
    bars = ax.barh(list(rc), list(rc.values()), color=[TEAL, AMBER, RED])
    ax.bar_label(bars, padding=3)
    ax.invert_yaxis()
    ax.set_xlabel("Responses")
    fig.tight_layout()
    return fig


def department_satisfaction(records):
    s = summarize(records)
    fig, ax = _fig("Average satisfaction by department")
    depts = s["by_department"]
    names = sorted(depts, key=lambda d: depts[d]["avg_satisfaction"])
    vals = [depts[d]["avg_satisfaction"] for d in names]
    bars = ax.barh(names, vals, color=BLUE)
    ax.bar_label(bars, fmt="%.2f", padding=3)
    ax.set_xlim(0, 5.5)
    ax.axvline(2.5, color=RED, ls="--", lw=1)
    ax.set_xlabel("Average satisfaction (red line = warning threshold)")
    fig.tight_layout()
    return fig


def sleep_vs_stress(records):
    fig, ax = _fig("Sleep vs stress")
    if records:
        xs = [r["sleep_hours"] for r in records]
        ys = [r["stress_level"] for r in records]
        ax.scatter(xs, ys, alpha=0.7, color=BLUE, edgecolor="white")
        if len(set(xs)) > 1:
            n = len(xs)
            mx, my = sum(xs) / n, sum(ys) / n
            slope = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sum((x - mx) ** 2 for x in xs)
            x0, x1 = min(xs), max(xs)
            ax.plot([x0, x1], [my + slope * (x0 - mx), my + slope * (x1 - mx)],
                    color=RED, lw=1.5, label="trend")
            ax.legend(frameon=False)
    ax.set_xlabel("Sleep hours per night")
    ax.set_ylabel("Stress level (1-10)")
    fig.tight_layout()
    return fig


def satisfaction_trend(records):
    s = summarize(records)
    fig, ax = _fig("Average satisfaction over time")
    m = s["monthly_satisfaction"]
    if m:
        ax.plot(list(m), list(m.values()), marker="o", color=TEAL, lw=2)
        ax.set_ylim(1, 5)
        ax.tick_params(axis="x", rotation=45)
    ax.set_ylabel("Avg satisfaction")
    fig.tight_layout()
    return fig


ALL_CHARTS = {
    "Satisfaction distribution": satisfaction_distribution,
    "Would recommend": recommend_breakdown,
    "Satisfaction by department": department_satisfaction,
    "Sleep vs stress": sleep_vs_stress,
    "Satisfaction trend": satisfaction_trend,
}


def fig_to_png(fig) -> bytes:
    buf = io.BytesIO()
    fig.savefig(buf, format="png", bbox_inches="tight")
    return buf.getvalue()

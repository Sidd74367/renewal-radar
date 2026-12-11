"""The precision step: plain date math and rules, no AI. Easy to test and to explain."""
from __future__ import annotations

from datetime import date, timedelta

from . import PRODUCTS

DUE_WITHIN_DAYS = 270  # decisions inside ~9 months are "Decision soon"


def _d(s):
    return date.fromisoformat(s) if s else None


def flag(c: dict, today: date | None = None) -> dict:
    today = today or date.today()
    end = _d(c.get("term_end"))
    if c.get("deadline"):
        deadline, deadline_label = _d(c["deadline"]["date"]), c["deadline"]["label"]
    elif end and c.get("notice_days"):
        deadline, deadline_label = end - timedelta(days=c["notice_days"]), f"{c['notice_days']}-day notice deadline"
    else:
        deadline, deadline_label = None, None

    annual = c.get("annual_value")
    if annual is None and c.get("total_value") and c.get("term_start") and end:
        years = max(1, round((end - _d(c["term_start"])).days / 365))
        annual = round(c["total_value"] / years)

    if c.get("risk"):
        status = "risk"
    elif end is None:
        status = "check"          # a customer, but we don't know when they decide
    elif end < today:
        status = "check"          # the latest term found has ended: was it renewed?
    elif (end - today).days <= DUE_WITHIN_DAYS:
        status = "due"
    else:
        status = "ok"

    return {
        **c,
        "annual_estimate": annual,
        "days_to_decision": (end - today).days if end else None,
        "deadline_date": deadline.isoformat() if deadline else None,
        "deadline_label": deadline_label,
        "days_to_deadline": (deadline - today).days if deadline else None,
        "status": status,
        "gaps": [p for p in PRODUCTS if p not in c.get("products", [])],
    }

"""Step 3, Flag: plain date math and rules, no AI. Easy to test and to explain."""
from __future__ import annotations

from datetime import date, timedelta

from . import PRODUCTS

DUE_WITHIN_DAYS = 270  # decisions inside ~9 months are "Decision soon"


def _d(s):
    return date.fromisoformat(s) if s else None


def flag(c: dict, today: date | None = None) -> dict:
    today = today or date.today()
    end = _d(c.get("term_end"))
    notice = end - timedelta(days=c["notice_days"]) if end and c.get("notice_days") else None
    annual = c.get("annual_value")
    if annual is None and c.get("total_value") and c.get("term_start") and end:
        years = max(1, round((end - _d(c["term_start"])).days / 365))
        annual = round(c["total_value"] / years)

    if c.get("risk"):
        status = "risk"
    elif end is None:
        status = "check"          # we know they're a customer but not when they decide
    elif end < today:
        status = "check"          # latest term found has ended: was it renewed?
    elif (end - today).days <= DUE_WITHIN_DAYS:
        status = "due"
    else:
        status = "ok"

    return {
        **c,
        "annual_estimate": annual,
        "days_to_decision": (end - today).days if end else None,
        "notice_deadline": notice.isoformat() if notice else None,
        "days_to_notice": (notice - today).days if notice else None,
        "status": status,
        "gaps": [p for p in PRODUCTS if p not in c.get("products", [])],
    }

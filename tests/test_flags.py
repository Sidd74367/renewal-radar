from datetime import date

from radar.extract import merge
from radar.flags import flag

TODAY = date(2026, 12, 10)


def test_due_with_notice_deadline():
    r = flag({"products": ["Deeds"], "term_end": "2027-06-30", "notice_days": 60, "annual_value": 43620}, TODAY)
    assert r["status"] == "due"
    assert r["days_to_decision"] == 202
    assert r["notice_deadline"] == "2027-05-01"
    assert r["gaps"] == ["Portal & forms", "Appeals & valuation", "Front Desk"]


def test_far_off_is_on_track_and_annual_is_estimated():
    r = flag({"products": ["Deeds"], "term_start": "2025-07-01", "term_end": "2028-06-30", "total_value": 131108}, TODAY)
    assert r["status"] == "ok"
    assert r["annual_estimate"] == 43703


def test_ended_term_needs_a_check():
    assert flag({"products": ["Deeds"], "term_end": "2026-06-30"}, TODAY)["status"] == "check"


def test_unknown_dates_need_a_check_and_risk_wins():
    assert flag({"products": ["Deeds"]}, TODAY)["status"] == "check"
    assert flag({"products": ["Deeds"], "risk": "access denied"}, TODAY)["status"] == "risk"


def test_merge_adds_up_same_year_contracts():
    m = merge([
        {"products": ["Deeds"], "annual_value": 116865, "term_end": "2026-06-30", "source": "a"},
        {"products": ["Portal & forms"], "annual_value": 94500, "term_end": "2026-06-30", "source": "b"},
        {"products": ["Deeds"], "annual_value": 100000, "term_end": "2025-06-30", "source": "c"},
    ])
    assert m["products"] == ["Deeds", "Portal & forms"]
    assert m["annual_value"] == 211365
    assert m["term_end"] == "2026-06-30"

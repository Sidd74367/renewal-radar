"""Output: data for the demo page, plus files Salesforce can import as-is.

Salesforce mapping (import with Data Import Wizard or Data Loader, upsert on Radar_Id__c):
  Account      one row per county, with renewal fields on the account
  Opportunity  one renewal opportunity per known decision date, one cross-sell per pitch
Custom fields to create once: Radar_Id__c, Products_Owned__c, Annual_Contract_Value__c,
Next_Decision_Date__c, Notice_Deadline__c, Renewal_Status__c, Source_Links__c.
"""
from __future__ import annotations

import csv
import json
from datetime import date
from pathlib import Path

STATUS_LABEL = {"due": "Decision soon", "ok": "On track", "check": "Check", "risk": "At risk"}


def _nice(iso: str) -> str:
    d = date.fromisoformat(iso)
    return f"{d:%b} {d.day}, {d.year}"


def page_row(r: dict) -> dict:
    """One county in the shape the demo page reads (docs/index.html)."""
    disp = r.get("display") or {}
    v = r.get("annual_estimate")
    return {
        "id": r["id"], "n": r["name"], "s": r["state"], "p": r.get("products", []), "v": v,
        "vt": disp.get("value") or (f"${v:,.0f} a year" if v else "Not in the public record"),
        "dec": r.get("term_end"),
        "decL": disp.get("decision") or (f"Term ends {_nice(r['term_end'])}" if r.get("term_end") else "Contract dates not in the public record"),
        "note": r.get("deadline_date"), "noteL": r.get("deadline_label"),
        "flag": r["status"] if r["status"] in ("check", "risk") else None,
        "flagT": disp.get("status") or STATUS_LABEL[r["status"]],
        "who": r.get("contact") or "Not stated", "since": r.get("customer_since") or "See sources",
        "sys": r.get("systems") or "Not stated",
        "sig": r.get("signals", []), "pitch": r.get("pitch", ""), "why": r.get("why", ""), "tp": r.get("talking_points", []),
        "src": [[s["title"], s["url"]] for s in r.get("sources", [])],
    }


def write_all(rows: list[dict], out: Path, publish: bool = False) -> None:
    out.mkdir(parents=True, exist_ok=True)
    (out / "radar.json").write_text(json.dumps(rows, indent=2))
    data_js = "window.RADAR=" + json.dumps([page_row(r) for r in rows], ensure_ascii=False) + ";\n"
    (out / "data.js").write_text(data_js)
    if publish:  # the GitHub Pages site reads docs/data.js
        Path("docs/data.js").write_text(data_js)

    with open(out / "salesforce_accounts.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Radar_Id__c", "Name", "BillingState", "Type", "Products_Owned__c", "Annual_Contract_Value__c",
                    "Next_Decision_Date__c", "Notice_Deadline__c", "Renewal_Status__c", "Source_Links__c"])
        for r in rows:
            w.writerow([r["id"], r["name"], r["state"], "Customer", ";".join(r.get("products", [])), r.get("annual_estimate") or "",
                        r.get("term_end") or "", r.get("deadline_date") or "", STATUS_LABEL[r["status"]],
                        " ".join(s["url"] for s in r.get("sources", []))])

    with open(out / "salesforce_opportunities.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Radar_Id__c", "Name", "Account.Radar_Id__c", "Type", "StageName", "CloseDate", "Amount", "Description"])
        for r in rows:
            if r.get("term_end") and r["status"] != "check":
                w.writerow([f"{r['id']}-renewal-{r['term_end']}", f"{r['name']} renewal ({r['term_end'][:4]})", r["id"], "Renewal",
                            "Prospecting", r.get("deadline_date") or r["term_end"], r.get("annual_estimate") or "",
                            f"Decision {r['term_end']}; {r.get('deadline_label') or 'no deadline found'} {r.get('deadline_date') or ''}".strip()])
            pitch = r.get("pitch")
            if pitch and pitch != "Save the account":
                w.writerow([f"{r['id']}-xsell-{pitch}", f"{r['name']}: {pitch}", r["id"], "Cross-sell", "Prospecting",
                            r.get("deadline_date") or r.get("term_end") or "", "", r.get("why", "")])

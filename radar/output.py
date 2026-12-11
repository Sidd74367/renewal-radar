"""Step 5, Output: data for the demo page, plus files Salesforce can import as-is.

Salesforce mapping (import with Data Import Wizard or Data Loader, upsert on Radar_Id__c):
  Account      one row per county, with renewal fields on the account
  Opportunity  one renewal opportunity per known decision date, one cross-sell per pitch
Custom fields to create once: Radar_Id__c, Products_Owned__c, Annual_Contract_Value__c,
Next_Decision_Date__c, Notice_Deadline__c, Renewal_Status__c, Source_Links__c.
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

STATUS_LABEL = {"due": "Decision soon", "ok": "On track", "check": "Check", "risk": "At risk"}


def write_all(rows: list[dict], out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    (out / "radar.json").write_text(json.dumps(rows, indent=2))
    # the demo page loads this file if it's next to index.html
    (out / "data.js").write_text("window.RADAR=" + json.dumps([page_row(r) for r in rows]) + ";\n")

    with open(out / "salesforce_accounts.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Radar_Id__c", "Name", "BillingState", "Type", "Products_Owned__c", "Annual_Contract_Value__c",
                    "Next_Decision_Date__c", "Notice_Deadline__c", "Renewal_Status__c", "Source_Links__c"])
        for r in rows:
            w.writerow([r["id"], r["name"], r["state"], "Customer", ";".join(r["products"]), r.get("annual_estimate") or "",
                        r.get("term_end") or "", r.get("notice_deadline") or "", STATUS_LABEL[r["status"]], " ".join(r.get("sources", []))])

    with open(out / "salesforce_opportunities.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Radar_Id__c", "Name", "Account.Radar_Id__c", "Type", "StageName", "CloseDate", "Amount", "Description"])
        for r in rows:
            if r.get("term_end") and r["status"] != "check":
                w.writerow([f"{r['id']}-renewal-{r['term_end']}", f"{r['name']} renewal ({r['term_end'][:4]})", r["id"], "Renewal",
                            "Prospecting", r.get("notice_deadline") or r["term_end"], r.get("annual_estimate") or "",
                            f"Decision {r['term_end']}; notice deadline {r.get('notice_deadline') or 'n/a'}"])
            pitch = (r.get("brief") or {}).get("pitch")
            if pitch and pitch != "Save the account":
                w.writerow([f"{r['id']}-xsell-{pitch}", f"{r['name']}: {pitch}", r["id"], "Cross-sell", "Prospecting",
                            r.get("notice_deadline") or r.get("term_end") or "", "", (r.get("brief") or {}).get("why", "")])


def page_row(r: dict) -> dict:
    """Shape one county for the demo page (same keys as its built-in data)."""
    b = r.get("brief") or {}
    return {
        "id": r["id"], "n": r["name"], "s": r["state"], "p": r["products"], "v": r.get("annual_estimate"),
        "vt": f"${r['annual_estimate']:,.0f} a year" if r.get("annual_estimate") else "Not in the public record",
        "dec": r.get("term_end"), "decL": f"Term ends {r['term_end']}" if r.get("term_end") else "Contract dates not in the public record",
        "note": r.get("notice_deadline"), "noteL": "Notice deadline",
        "flag": r["status"] if r["status"] in ("check", "risk") else None,
        "flagT": STATUS_LABEL[r["status"]], "who": r.get("contact") or "Not stated", "since": "See sources", "sys": "Not stated",
        "sig": b.get("signals", []), "pitch": b.get("pitch", ""), "why": b.get("why", ""), "tp": b.get("talking_points", []),
        "src": [[u.rsplit("/", 1)[-1][:60] or u, u] for u in r.get("sources", [])],
    }

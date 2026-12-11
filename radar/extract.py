"""Step 2, Read: turn each contract document into the same fixed fields, then merge per county."""
from __future__ import annotations

from . import PRODUCTS, VENDOR
from .llm import ask_json

FIELDS = """{
  "is_vendor_contract": true/false,      // does this document set or renew terms with the vendor?
  "products": [],                        // any of: %s
  "annual_value": number or null,        // yearly fee in USD for the current term
  "total_value": number or null,         // total or not-to-exceed amount, if stated
  "term_start": "YYYY-MM-DD" or null,
  "term_end": "YYYY-MM-DD" or null,      // end of the CURRENT term
  "auto_renews": true/false/null,       // true only if it renews automatically; "renews with board approval" is false
  "notice_days": integer or null,        // days of notice needed to stop a renewal
  "price_increase_pct": number or null,  // yearly increase, if stated
  "contact": string or null,             // customer contact or requesting official
  "risk": string or null,                // ONLY a threat to the relationship (access cut off, complaints,
                                         // budget cuts, cancellation talk). Ordinary contract terms are not risks.
  "evidence": string                     // one short quote that supports term_end or value
}""" % ", ".join(PRODUCTS)

PROMPT = """You read public county documents for a sales team at {vendor}.
Product mapping: deed reading / change of ownership / sales verification -> "Deeds";
online filings / taxpayer portal / exemption forms -> "Portal & forms";
appeals / valuation tools -> "Appeals & valuation"; Front Desk -> "Front Desk".
Use only what the document says. If a field isn't stated, use null. Do not guess dates.
Reply with JSON only, in exactly this shape:
{fields}

County: {county}
Document title: {title}
Document text (may be OCR'd and messy):
\"\"\"
{text}
\"\"\""""


def extract(doc, county_name: str, engine: str) -> dict:
    prompt = PROMPT.format(vendor=VENDOR, fields=FIELDS, county=county_name, title=doc.title, text=doc.text[:30000])
    out = ask_json(prompt, engine)
    out["source"], out["title"] = doc.url, doc.title
    return out


def merge(records: list[dict]) -> dict:
    """Combine every vendor document for one county: union products, keep the latest term."""
    # Minutes or news (is_vendor_contract false) still tell us products and risks, but not terms or prices.
    recs = [r for r in records if r.get("is_vendor_contract", True)]
    merged = {"products": sorted({p for r in records for p in (r.get("products") or []) if p in PRODUCTS}, key=PRODUCTS.index)}
    latest = max((r for r in recs if r.get("term_end")), key=lambda r: r["term_end"], default=None)
    base = latest or (recs[0] if recs else {})
    for k in ("annual_value", "total_value", "term_start", "term_end", "auto_renews", "notice_days", "price_increase_pct", "contact"):
        merged[k] = base.get(k)
    # several products billed separately in the same year (e.g. two contracts): add them up
    if latest:
        same = [r for r in recs if r.get("term_end") == latest["term_end"] and r.get("annual_value")]
        if len(same) > 1:
            merged["annual_value"] = sum(r["annual_value"] for r in same)
    merged["risk"] = next((r["risk"] for r in records if r.get("risk")), None)
    merged["sources"] = [{"title": r.get("title") or r["source"], "url": r["source"]} for r in records if r.get("source")]
    return merged

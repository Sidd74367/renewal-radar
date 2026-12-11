"""Renewal radar.

  python run.py build                       # find -> read -> flag -> brief -> output, using Claude Code
  python run.py build --engine api          # same, using an Anthropic API key
  python run.py build --engine replay       # no AI calls: uses the hand-checked answers in golden.json
  python run.py eval                        # score the AI's contract reading against golden.json
  python run.py build --only kern,tulsa     # just some counties
"""
from __future__ import annotations

import argparse
import json
from datetime import date
from pathlib import Path

from radar import PRODUCTS, sources
from radar.brief import news, write_brief
from radar.extract import extract, merge
from radar.flags import flag
from radar.output import write_all

GOLDEN = json.loads(Path("golden.json").read_text())


def read_county(county: dict, engine: str, add_known: bool = True) -> dict:
    if engine == "replay":
        rec = dict(GOLDEN[county["id"]])
        rec["sources"] = county.get("docs", [])
    else:
        docs = sources.find(county)
        print(f"  found {len(docs)} document(s) naming the vendor")
        recs = []
        for d in docs:
            try:
                recs.append(extract(d, county["name"], engine))
            except SystemExit:
                raise
            except Exception as e:  # unreadable reply or failed call: skip this document, don't invent data
                print(f"  ! skipped {d.url} ({type(e).__name__}: {str(e)[:200]})")
        rec = merge(recs)
    owned = set(rec.get("products") or []) | (set(county.get("known_products", [])) if add_known else set())
    rec["products"] = [p for p in PRODUCTS if p in owned]
    return {"id": county["id"], "name": county["name"], "state": county["state"], **rec}


def build(args) -> None:
    counties = json.loads(Path(args.counties).read_text())
    if args.only:
        keep = set(args.only.split(","))
        counties = [c for c in counties if c["id"] in keep]
    today = date.fromisoformat(args.today) if args.today else date.today()
    rows = []
    for c in counties:
        print(f"- {c['name']}, {c['state']}")
        row = flag(read_county(c, args.engine), today)
        if args.engine != "replay" and not args.no_briefs:
            try:
                row["brief"] = write_brief(row, news(c.get("news_query", c["name"])), args.engine)
            except Exception as e:  # no brief is better than a made-up one
                print(f"  ! brief skipped ({type(e).__name__}: {str(e)[:200]})")
        rows.append(row)
        print(f"  {row['status']:>5} | ends {row.get('term_end') or 'unknown'} | gaps: {', '.join(row['gaps'])}")
    write_all(rows, Path(args.out))
    print(f"\nWrote {args.out}/radar.json, data.js, salesforce_accounts.csv, salesforce_opportunities.csv")


def evaluate(args) -> None:
    """How often does the AI read each field the same way a person did?"""
    counties = json.loads(Path(args.counties).read_text())
    fields = ["products", "annual_value", "term_end", "auto_renews", "notice_days"]
    hits = {f: 0 for f in fields}
    n = 0
    for c in counties:
        # score only what was read from documents, not products added by hand in counties.json
        got, want = read_county(c, args.engine, add_known=False), GOLDEN[c["id"]]
        n += 1
        for f in fields:
            ok = sorted(got.get(f) or []) == sorted(want.get(f) or []) if f == "products" else got.get(f) == want.get(f)
            hits[f] += ok
            if not ok:
                print(f"  {c['id']:>9} {f}: got {got.get(f)!r}, expected {want.get(f)!r}")
    print("\nField accuracy vs hand-checked answers:")
    for f in fields:
        print(f"  {f:<14} {hits[f]}/{n}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["build", "eval"])
    ap.add_argument("--engine", choices=["claude-code", "api", "replay"], default="claude-code")
    ap.add_argument("--counties", default="counties.json")
    ap.add_argument("--only", help="comma-separated county ids")
    ap.add_argument("--out", default="out")
    ap.add_argument("--today", help="pretend today is YYYY-MM-DD (for repeatable demos)")
    ap.add_argument("--no-briefs", action="store_true", help="skip news and briefs")
    a = ap.parse_args()
    build(a) if a.command == "build" else evaluate(a)

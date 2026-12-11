"""Renewal radar.

The research (find and read each county's contracts, write the briefs) is done by Claude Code
following RADAR.md. This script does the parts that must be exact.

  python run.py build --research research/demo-2026-12-10.json            # flags, page data, Salesforce files
  python run.py build --research research/<date>.json --publish          # also update docs/data.js (the live page)
  python run.py eval  --research research/<date>.json                    # score a research run vs golden.json

Scheduled mode (no person in the loop, e.g. a weekly job on a server):
  python run.py auto                    # fetch documents itself, Claude Code reads them
  python run.py auto --engine api       # same with ANTHROPIC_API_KEY
"""
from __future__ import annotations

import argparse
import json
from datetime import date
from pathlib import Path

from radar import PRODUCTS
from radar.flags import flag
from radar.output import write_all

FIELDS = ["products", "annual_value", "term_end", "auto_renews", "notice_days"]


def load_research(path: str) -> dict:
    return json.loads(Path(path).read_text())["counties"]


def build(args) -> None:
    counties = json.loads(Path(args.counties).read_text())
    research = load_research(args.research)
    today = date.fromisoformat(args.today) if args.today else date.today()
    rows = []
    for c in counties:
        if c["id"] not in research:
            print(f"- {c['name']}: not in this research file, skipped")
            continue
        row = flag({"id": c["id"], "name": c["name"], "state": c["state"], **research[c["id"]]}, today)
        rows.append(row)
        print(f"- {c['name']:<17} {row['status']:>5} | ends {row.get('term_end') or 'unknown':<10} | gaps: {', '.join(row['gaps'])}")
    write_all(rows, Path(args.out), publish=args.publish)
    print(f"\nWrote {args.out}/: radar.json, data.js, salesforce_accounts.csv, salesforce_opportunities.csv"
          + (" (and docs/data.js)" if args.publish else ""))


def _same(field, got, want):
    if field == "products":
        return sorted(got or []) == sorted(want or [])
    return got == want


def evaluate(args) -> None:
    """How often does a research run read each field the same way the hand check did?"""
    golden = {k: v for k, v in json.loads(Path("golden.json").read_text()).items() if not k.startswith("_")}
    research = load_research(args.research)
    hits, total = {f: 0 for f in FIELDS}, 0
    for cid, want in golden.items():
        got = research.get(cid)
        if got is None:
            print(f"  {cid:>9}: missing from research file")
            continue
        total += 1
        for f in FIELDS:
            if _same(f, got.get(f), want.get(f)):
                hits[f] += 1
            else:
                print(f"  {cid:>9} {f}: research {got.get(f)!r} vs golden {want.get(f)!r}")
    print(f"\nField accuracy vs hand-checked answers ({total} counties):")
    for f in FIELDS:
        print(f"  {f:<14} {hits[f]}/{total}")
    print(f"  {'overall':<14} {sum(hits.values())}/{total * len(FIELDS)}")


def auto(args) -> None:
    """Scheduled mode: fetch documents and read them without a person. Writes a research file."""
    from radar.auto import run_auto

    path = run_auto(json.loads(Path(args.counties).read_text()), args.engine, args.only)
    print(f"\nWrote {path}. Next: python run.py build --research {path}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["build", "eval", "auto"])
    ap.add_argument("--research", default="research/demo-2026-12-10.json")
    ap.add_argument("--counties", default="counties.json")
    ap.add_argument("--out", default="out")
    ap.add_argument("--today", help="pretend today is YYYY-MM-DD (repeatable demos)")
    ap.add_argument("--publish", action="store_true", help="also write docs/data.js for the live page")
    ap.add_argument("--engine", choices=["claude-code", "api"], default="claude-code", help="auto mode only")
    ap.add_argument("--only", help="auto mode only: comma-separated county ids")
    a = ap.parse_args()
    {"build": build, "eval": evaluate, "auto": auto}[a.command](a)

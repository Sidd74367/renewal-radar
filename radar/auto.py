"""Scheduled mode: fetch, read and brief with no person in the loop. Writes a research file
in the same shape Claude Code writes when it follows RADAR.md, so `run.py build` and
`run.py eval` work on either."""
from __future__ import annotations

import json
from datetime import date
from pathlib import Path

from . import PRODUCTS, sources
from .brief import news, write_brief
from .extract import extract, merge
from .flags import flag


def run_auto(counties: list[dict], engine: str, only: str | None = None) -> Path:
    keep = set(only.split(",")) if only else None
    out = {"as_of": date.today().isoformat(), "made_by": f"run.py auto ({engine})", "counties": {}}
    for c in counties:
        if keep and c["id"] not in keep:
            continue
        print(f"- {c['name']}, {c['state']}")
        docs = sources.find(c)
        print(f"  {len(docs)} document(s) name the vendor")
        rec = merge([extract(d, c["name"], engine) for d in docs])
        owned = set(rec.get("products") or []) | set(c.get("known_products", []))
        rec["products"] = [p for p in PRODUCTS if p in owned]
        flagged = flag({"name": c["name"], "state": c["state"], **rec})
        rec.update(write_brief(flagged, news(c.get("news_query", c["name"])), engine))
        out["counties"][c["id"]] = rec
    path = Path("research") / f"auto-{date.today().isoformat()}.json"
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(out, indent=2))
    return path

"""Step 4, Brief: recent news from free Google News RSS, then a one-page account brief from Claude."""
from __future__ import annotations

import json
import urllib.parse
import xml.etree.ElementTree as ET

import requests

from . import PRODUCTS, VENDOR
from .llm import ask_json

UA = {"User-Agent": "renewal-radar/0.1"}


def news(query: str, n: int = 6) -> list[dict]:
    url = "https://news.google.com/rss/search?" + urllib.parse.urlencode({"q": query, "hl": "en-US", "gl": "US", "ceid": "US:en"})
    try:
        root = ET.fromstring(requests.get(url, headers=UA, timeout=30).content)
    except Exception as e:
        print(f"  ! news lookup failed for {query!r} ({e})")
        return []
    return [{"title": i.findtext("title"), "url": i.findtext("link"), "date": i.findtext("pubDate")} for i in root.iter("item")][:n]


PROMPT = """You prepare one-page account briefs for {vendor}'s account managers.
Products: {products}.
Write for a busy seller: plain words, short sentences, no hype. Use only the facts below;
if something isn't known, say so rather than guess. Reply with JSON only:
{{
  "signals": [2-3 short factual observations from the contract or the news],
  "pitch": one of {products} or "Save the account",
  "why": one or two sentences on why that is the next step,
  "talking_points": [3 short, specific points for the next call]
}}

Account facts (from public contracts, already checked):
{facts}

Recent news headlines:
{news}"""


def write_brief(c: dict, headlines: list[dict], engine: str) -> dict:
    facts = {k: c.get(k) for k in ("name", "state", "products", "gaps", "annual_estimate", "total_value", "term_end", "auto_renews",
                                    "notice_deadline", "days_to_decision", "status", "contact", "risk")}
    prompt = PROMPT.format(vendor=VENDOR, products=json.dumps(PRODUCTS), facts=json.dumps(facts, indent=2),
                           news="\n".join(f"- {h['title']} ({h['date']})" for h in headlines) or "- none found")
    return ask_json(prompt, engine)

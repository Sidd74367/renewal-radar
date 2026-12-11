"""Step 1, Find: collect public documents that mention the vendor for each county.

Two routes, both free:
  * Legistar: many counties publish board agendas through Legistar, which has a public
    OData API (webapi.legistar.com). We search agenda items whose title names the vendor
    and pull their attachments.
  * Seed URLs: for counties on other systems, known board-document links listed in
    counties.json are fetched directly.

Every download is cached in cache/docs so reruns cost nothing and are repeatable.
"""
from __future__ import annotations

import hashlib
import io
import os
import re
from dataclasses import dataclass
from html.parser import HTMLParser
from pathlib import Path

import requests

from . import VENDOR

CACHE = Path("cache/docs")
UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_0) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"}
LEGISTAR = "https://webapi.legistar.com/v1/{client}"


@dataclass
class Doc:
    county_id: str
    url: str
    title: str
    text: str


class _Text(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts, self._skip = [], False

    def handle_starttag(self, tag, attrs):
        self._skip = tag in ("script", "style", "nav", "footer")

    def handle_endtag(self, tag):
        self._skip = False

    def handle_data(self, data):
        if not self._skip and data.strip():
            self.parts.append(data.strip())


def _cached_get(url: str) -> bytes:
    CACHE.mkdir(parents=True, exist_ok=True)
    path = CACHE / hashlib.sha1(url.encode()).hexdigest()
    if path.exists():
        return path.read_bytes()
    for attempt in (1, 2):  # some county sites are slow or flaky: retry once
        try:
            r = requests.get(url, headers=UA, timeout=60)
            r.raise_for_status()
            break
        except requests.RequestException:
            if attempt == 2:
                raise
    path.write_bytes(r.content)
    return r.content


def to_text(raw: bytes, url: str) -> str:
    """PDF or HTML bytes -> plain text."""
    if raw[:4] == b"%PDF" or url.lower().endswith(".pdf"):
        from pypdf import PdfReader

        reader = PdfReader(io.BytesIO(raw))
        text = "\n".join((p.extract_text() or "") for p in reader.pages)
    else:
        p = _Text()
        p.feed(raw.decode("utf-8", "ignore"))
        text = "\n".join(p.parts)
    return re.sub(r"[ \t]+", " ", text)


def legistar_docs(county: dict) -> list[Doc]:
    """Agenda items whose title names the vendor, plus their attachments."""
    client = county["legistar_client"]
    base = LEGISTAR.format(client=client)
    params = {"$filter": f"substringof('{VENDOR}',MatterTitle)", "$orderby": "MatterIntroDate desc", "$top": "50"}
    token = os.getenv(county.get("legistar_token_env", ""), "")
    if token:
        params["token"] = token
    try:
        matters = requests.get(f"{base}/matters", params=params, headers=UA, timeout=60).json()
    except Exception as e:  # some clients require a token; fall back to seed links
        print(f"  ! {county['name']}: Legistar search unavailable ({e}); using seed links")
        return []
    docs = []
    for m in matters:
        title = m.get("MatterTitle", "")
        body = f"{title}\nFile: {m.get('MatterFile')}\nIntroduced: {m.get('MatterIntroDate')}\nStatus: {m.get('MatterStatusName')}"
        docs.append(Doc(county["id"], f"https://{client}.legistar.com/LegislationDetail.aspx?ID={m['MatterId']}&GUID={m.get('MatterGuid','')}", title, body))
        atts = requests.get(f"{base}/matters/{m['MatterId']}/attachments", params={"token": token} if token else None, headers=UA, timeout=60).json()
        for a in atts:
            link = a.get("MatterAttachmentHyperlink")
            if link:
                try:
                    docs.append(Doc(county["id"], link, a.get("MatterAttachmentName", title), to_text(_cached_get(link), link)))
                except Exception as e:  # one bad attachment shouldn't stop the run
                    print(f"  ! {county['name']}: skipped attachment {link} ({e})")
    return docs


def seed_docs(county: dict) -> list[Doc]:
    docs = []
    for url in county.get("docs", []):
        try:
            docs.append(Doc(county["id"], url, url.rsplit("/", 1)[-1], to_text(_cached_get(url), url)))
        except Exception as e:
            print(f"  ! {county['name']}: could not fetch {url} ({e})")
    return docs


def find(county: dict) -> list[Doc]:
    docs = legistar_docs(county) if county.get("legistar_client") else []
    docs += seed_docs(county)
    # keep only documents that actually mention the vendor
    return [d for d in docs if VENDOR.lower() in d.text.lower() or VENDOR.lower() in d.title.lower()]

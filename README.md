# Renewal radar

A tool that reads **public county board documents** to track a govtech vendor's contracts: what each customer owns, when it next decides to renew, which accounts need attention, and what to pitch next. It writes a one-page brief per county and files Salesforce can import.

Built as a demo for the Just Appraised GTM Engineer role, on 8 existing customers.

**Live demo:** https://sidd74367.github.io/renewal-radar/

## Why

County software contracts are public. Renewals are approved at board meetings, usually around the July 1 fiscal year, and the documents state the products, price, term and notice clause. A sales team that reads them gets:

- **Renewal alerts** with real dates and notice deadlines
- **Early warning**, e.g. a county whose clerk cut off deed access, or a renewal approved late
- **Cross-sell gaps**: which customers don't own a product yet
- **Account research** in one page, with a source for every fact

## How it works: AI where judgment matters, code where precision matters

| Claude Code + `RADAR.md` (judgment) | | Python `run.py` (precision) |
|---|---|---|
| **1 Find** contracts on county sites, agendas and news | → `research/<date>.json` → | **4 Flag** days left, notice deadlines, gaps |
| **2 Read** each into the same fields | | **5 Check** score against the answer key |
| **3 Brief** signals, next pitch, talking points | | **6 Output** the page and Salesforce files |

- **Judgment (Claude Code):** county websites are messy. Finding the latest order form, piecing sources together and reading a clause like "renews with board approval" correctly needs search and judgment. [`RADAR.md`](RADAR.md) is the written procedure Claude Code follows, with field-by-field rules. It writes `research/<date>.json`.
- **Precision (Python):** dates, day counts, deadlines, status rules and file formats must be exact every time. [`radar/flags.py`](radar/flags.py) and [`radar/output.py`](radar/output.py) do that, with unit tests.
- **Trust:** [`golden.json`](golden.json) is a hand-checked answer key for all 8 counties. `python run.py eval` scores any research run against it, field by field.

## Run it (free on a Claude Pro or Max plan)

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

python run.py build                      # flags + files from the reference research (research/demo-2026-12-10.json)
python run.py eval                       # reference run vs answer key: 40/40
```

**A fresh research run:** open the folder in Claude Code and say *"Do a research run using RADAR.md."* It writes `research/<date>.json`, then:

```bash
python run.py eval  --research research/<date>.json             # how close to the answer key?
python run.py build --research research/<date>.json --publish   # update the live page (docs/data.js)
```

## Scheduled mode

For a weekly job on a server with no person in the loop, `python run.py auto` fetches documents itself (Legistar API plus the links in `counties.json`), has Claude read them (`--engine claude-code`, or `--engine api` with `ANTHROPIC_API_KEY`) and writes a research file in the same shape. It is faster and cheaper but weaker on messy sources, so its output goes through `eval` before anyone acts on it.

## Salesforce

`out/salesforce_accounts.csv` and `out/salesforce_opportunities.csv` import with the Data Import Wizard or Data Loader, upserting on `Radar_Id__c`:

| What the tool finds | Salesforce |
|---|---|
| Products owned | Account: Products_Owned__c |
| Next decision date | Account: Next_Decision_Date__c |
| Notice deadline | Renewal opportunity: close date |
| Annual value | Renewal opportunity: amount |
| Status | Account: Renewal_Status__c |
| Next pitch | Cross-sell opportunity |

## Files

| Path | What it is |
|---|---|
| `RADAR.md`, `CLAUDE.md` | Instructions Claude Code follows |
| `counties.json` | Counties to track, with known document links and notes |
| `research/` | Research runs; `demo-2026-12-10.json` is the hand-checked reference |
| `golden.json` | Answer key for `eval` |
| `radar/` | Python: flags, output, and scheduled mode |
| `docs/` | The GitHub Pages site; `data.js` comes from `run.py build --publish` |
| `tests/` | Unit tests: `python -m pytest -q tests` |

## Add counties, or prospects

Add an entry to `counties.json`. The same process works on counties that **aren't customers yet**: ask Claude Code to research a competitor's contracts or "assessor software" agenda items to find who is buying.

## Limits, honestly

- Some county sites block scripts or move files; the research step notes any source that won't load.
- Some facts aren't in a contract: Tulsa's Front Desk comes from a Just Appraised staff LinkedIn post, White County's risk from meeting minutes. The sources say so.
- Demo data was checked on Dec 10, 2026. Contracts change; rerun before acting.

Built by Siddharth Capoor. Uses only public records; not affiliated with Just Appraised.

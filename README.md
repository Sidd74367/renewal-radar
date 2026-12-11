# Renewal radar

A small tool that reads **public county board documents** to track a govtech vendor's contracts: who owns what, when each county next decides to renew, which accounts need attention, and what to pitch next. It writes a one-page brief per county and files Salesforce can import.

Built as a demo for the Just Appraised GTM Engineer role, on 8 existing customers.

**Live demo:** [docs/index.html](docs/index.html) (GitHub Pages link: `https://<your-username>.github.io/renewal-radar/`)

## Why

County software contracts are public. Renewals are approved at board meetings, usually around the July 1 fiscal year, and the documents state the products, price, term and notice clause. A sales team that reads them gets:

- **Renewal alerts** with real dates and notice deadlines, not guesses
- **Early warning**, e.g. a county whose clerk cut off deed access, or a renewal that was approved late
- **Cross-sell gaps**: which customers don't have a product yet
- **Account research** in one page, with a source for every fact

## How it works

```
counties.json ──► 1 Find ──► 2 Read ──► 3 Flag ──► 4 Brief ──► 5 Output
                 Legistar    Claude     date math   news +      radar.json, data.js,
                 API + seed  reads each and rules   Claude      Salesforce CSVs
                 board docs  contract   (no AI)     writes it
```

1. **Find** (`radar/sources.py`): searches each county's Legistar agenda API for items naming the vendor and downloads attachments. Counties on other systems use known board-document links. Everything is cached.
2. **Read** (`radar/extract.py`): Claude turns each document into the same fields: products, annual value, term dates, auto-renewal, notice days, contact, risks. Documents for one county are merged.
3. **Flag** (`radar/flags.py`): plain Python. Days to decision, notice deadline, status (`due`, `ok`, `check`, `risk`) and product gaps. Unit-tested.
4. **Brief** (`radar/brief.py`): pulls recent headlines from free Google News RSS; Claude writes signals, the next pitch and talking points.
5. **Output** (`radar/output.py`): `radar.json`, `data.js` for the page, `salesforce_accounts.csv` and `salesforce_opportunities.csv`.

## Run it (free on a Claude Pro or Max plan)

```bash
git clone https://github.com/<your-username>/renewal-radar && cd renewal-radar
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

python run.py build --engine replay       # no AI: checks the pipeline end to end in seconds
python run.py build                       # real run: AI steps go through Claude Code
python run.py eval                        # score the AI's contract reading vs hand-checked answers
```

The default engine, `claude-code`, runs Claude Code in headless mode (`claude -p`), so it uses your Claude subscription. **Don't set `ANTHROPIC_API_KEY`**, or Claude Code bills the API instead.

To run it on a schedule inside a company, use `--engine api` with an `ANTHROPIC_API_KEY` (and `pip install anthropic`).

Useful flags: `--only kern,tulsa`, `--today 2026-12-10` (repeatable demos), `--no-briefs`.

## Accuracy

`golden.json` holds the contract fields for all 8 counties, checked by hand against each source on Dec 10, 2026. `python run.py eval` compares the AI's reading field by field and prints any mismatch, so you know which fields to trust before anyone acts on them.

## Salesforce

Import the two CSVs with the Data Import Wizard or Data Loader, upserting on `Radar_Id__c`:

| File | Object | Key fields |
|---|---|---|
| `salesforce_accounts.csv` | Account | Products_Owned__c, Annual_Contract_Value__c, Next_Decision_Date__c, Notice_Deadline__c, Renewal_Status__c |
| `salesforce_opportunities.csv` | Opportunity | One renewal per decision date (close date = notice deadline), one cross-sell per pitch |

The custom fields need creating once. A direct upsert through the Salesforce API is a small next step.

## The demo page

`docs/index.html` is one self-contained file with the 8 hand-checked counties built in. After a real run, copy `out/data.js` next to it and the page shows the fresh output instead. To publish: Settings → Pages → deploy from a branch, `main`, folder `/docs`.

## Add counties, or prospects

Add an entry to `counties.json` with the county's `legistar_client` (the subdomain of its `*.legistar.com` site) and/or known document links. The same pipeline works on counties that **aren't customers yet**: point it at competitors' names or at "assessor software" agenda items to find who is buying.

## Limits, honestly

- Not every county uses Legistar. Others need a seed link, so discovery isn't fully automatic yet.
- Scanned PDFs can extract badly; the `evidence` quote on every reading makes errors easy to spot.
- Some products (e.g. Tulsa's Front Desk) are announced publicly before any contract appears; `known_products` in `counties.json` covers that.
- Demo data was checked on Dec 10, 2026. Contracts change; rerun before acting.

Built by Siddharth Capoor. Uses only public records; not affiliated with Just Appraised.

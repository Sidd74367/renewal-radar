# RADAR.md: the research step, done by Claude Code

This file tells Claude Code how to do the **judgment** half of the renewal radar: find each county's public contract documents, read them, and write a research file. The Python script then does the **precision** half: dates, flags, Salesforce files and the accuracy check.

Why split it: finding and reading messy county documents needs search, links between sources and judgment calls. Date math and file formats need to be exact every time. So AI does the first and code does the second.

## How to run it

Open this folder in Claude Code and say: **"Do a research run using RADAR.md."** Optionally add "only for kern, tulsa" or "for these counties: …".

## The task

For each county in `counties.json` (or only the ones asked for):

1. **Find** the vendor's current contract documents (the vendor is Just Appraised).
   - Start from the county's `docs` links and `note` in `counties.json`.
   - Then search the web: `"<county name>" "Just Appraised"`, plus words like *order form*, *renewal*, *agreement*, *board of supervisors*, *commissioners*, *agenda*.
   - Prefer primary sources: the county's own site, its Legistar or agenda portal, signed order forms and board letters. Use summaries (news, contract aggregators) only when no primary source is reachable, and say so in that source's `title`.
   - Use the **latest** document for current terms. Older ones can fill in `customer_since`.
2. **Read** each document and fill the contract fields below, following the rules.
3. **Look for signals**: a quick news search on the county's assessor or appraiser office for the last 12 months (backlogs, appeals, staffing, budget cuts, new laws, elections).
4. **Write the brief**: signals, the next product to pitch, why, and three talking points.
5. **Save** everything to `research/<today's date>.json` in exactly the shape of `research/demo-2026-12-10.json`.
6. **Run the script**, then report:
   ```
   python run.py build --research research/<date>.json
   python run.py eval  --research research/<date>.json
   ```
   For every mismatch the eval prints, open the source again and say who is right, the research file or `golden.json`, with the line that proves it. Do not edit `golden.json`.

## Field rules

| Field | Rule |
|---|---|
| `products` | Any of: `Deeds`, `Portal & forms`, `Appeals & valuation`, `Front Desk`. Deed reading, change of ownership and sales verification are `Deeds`. Online filings, taxpayer portal and exemption forms are `Portal & forms`. A product announced publicly but with no contract can be included only if a source names it. |
| `annual_value` | The fee for the **current** contract year, in USD. If the document lists a fee per year, use this year's. If it only gives a multi-year total, leave this `null` and fill `total_value`. If two contracts run in the same year (e.g. two products), add them up. |
| `total_value` | The total or not-to-exceed amount, if stated. |
| `term_start`, `term_end` | The **current** term, as `YYYY-MM-DD`. Never guess a date. `null` if not stated. |
| `auto_renews` | `true` only if the document says the term renews automatically. "Renews with board approval" or a one-year term with no renewal clause is `false`. |
| `notice_days` | Days of notice needed to stop a renewal, if stated. |
| `deadline` | Optional. A known date that matters before the term ends and isn't a notice clause, such as when the board usually approves the renewal: `{"date": "YYYY-MM-DD", "label": "..."}`. |
| `risk` | Only something that threatens the relationship: access cut off, complaints, budget cuts, cancellation talk. Ordinary contract terms are **not** risks. `null` otherwise. |
| `contact` | The named official or contract contact, with title if given. Names and titles only, no emails or phone numbers. |
| `display` | Short human text for the page: `value` (e.g. "$43,697 this year (Jul 2026 to Jun 2027)"), `decision` (e.g. "Term ends Jun 30, 2027"), and optionally `status` (e.g. "Confirm dates"). |
| `signals` | Two or three short, factual observations, each traceable to a source. |
| `pitch` | One product from the list above that the county doesn't own, or `"Save the account"` if there is a risk. |
| `why`, `talking_points` | One or two sentences, then three specific points for the next call. |
| `sources` | Every document used: `{"title": "...", "url": "..."}`. Every number and date must come from one of these. |

## Rules of the road

- Public sources only. Don't contact anyone, sign in anywhere or fill in forms.
- If a fact isn't in a source, leave it `null` and say so in `display`. Never fill a gap with a guess.
- If a source won't load, try once more, then note it in your report and move on.
- Don't edit `golden.json`, `docs/index.html` or the Python code during a research run.

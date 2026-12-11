# Notes for Claude Code

- **Research runs** ("do a research run", "update the radar"): follow `RADAR.md` exactly.
- **Code changes**: run `python -m pytest -q tests` and `python run.py build --research research/demo-2026-12-10.json` before committing.
- Never edit `golden.json` (the hand-checked answer key) unless asked.
- `docs/` is the GitHub Pages site. `docs/data.js` is written by `run.py build --publish`.

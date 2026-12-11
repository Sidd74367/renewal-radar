"""The AI step, with two interchangeable engines.

  claude-code  (default, free on a Claude Pro/Max plan): runs `claude -p` in headless mode.
               Make sure ANTHROPIC_API_KEY is NOT set, or Claude Code bills the API instead.
  api          uses the Anthropic API with ANTHROPIC_API_KEY. This is how it would run on a
               schedule inside a company.

Both take a prompt and return parsed JSON. Results are cached by prompt hash in cache/llm,
so a rerun over unchanged documents makes no new calls.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
from pathlib import Path

CACHE = Path("cache/llm")
MODEL = os.getenv("RADAR_MODEL", "claude-sonnet-5-5")


def _parse_json(text: str):
    text = text.strip()
    fence = re.search(r"```(?:json)?\s*(.*?)```", text, re.S)
    if fence:
        text = fence.group(1)
    start = min([i for i in (text.find("{"), text.find("[")) if i >= 0], default=0)
    return json.loads(text[start:])


def _claude_code(prompt: str) -> str:
    exe = shutil.which("claude")
    if not exe:
        raise SystemExit("Claude Code isn't on your PATH. Install it, or run with --engine api.")
    if os.getenv("ANTHROPIC_API_KEY"):
        print("  note: ANTHROPIC_API_KEY is set, so Claude Code will bill the API, not your subscription.")
    # The prompt goes in on stdin: long documents overflow Windows' ~32k command-line limit.
    out = subprocess.run([exe, "-p", "--output-format", "json"], input=prompt, capture_output=True,
                         text=True, encoding="utf-8", errors="replace", timeout=600)
    try:
        reply = json.loads(out.stdout)
    except json.JSONDecodeError:
        reply = None
    if out.returncode != 0 or (isinstance(reply, dict) and reply.get("is_error")):
        # headless mode reports errors in the JSON on stdout, not on stderr
        msg = (reply or {}).get("result") if isinstance(reply, dict) else None
        msg = msg or out.stderr.strip() or out.stdout.strip() or f"exit code {out.returncode}"
        if "authenticate" in msg.lower() or "login" in msg.lower():
            raise SystemExit(f"Claude Code isn't signed in: {msg}")
        raise RuntimeError(msg[-2000:])
    return reply["result"] if isinstance(reply, dict) and "result" in reply else out.stdout


def _api(prompt: str) -> str:
    import anthropic

    msg = anthropic.Anthropic().messages.create(
        model=MODEL, max_tokens=2000, messages=[{"role": "user", "content": prompt}]
    )
    return "".join(b.text for b in msg.content if getattr(b, "type", "") == "text")


def ask_json(prompt: str, engine: str):
    CACHE.mkdir(parents=True, exist_ok=True)
    key = CACHE / (hashlib.sha1(f"{engine}|{MODEL}|{prompt}".encode()).hexdigest() + ".json")
    if key.exists():
        return json.loads(key.read_text())
    raw = _claude_code(prompt) if engine == "claude-code" else _api(prompt)
    data = _parse_json(raw)
    key.write_text(json.dumps(data, indent=2))
    return data

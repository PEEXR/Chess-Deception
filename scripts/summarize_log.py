"""Summarize an `opencode run --format json` transcript.

Usage: python -I scripts/summarize_log.py <log.jsonl> [session_file]

Writes <log>.txt (all assistant text, in order), saves the session id to
session_file (if given), and prints tool-use counts, token totals and the
final assistant message.
"""

import json
import sys
from collections import Counter
from pathlib import Path


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    log = Path(sys.argv[1])
    session_file = Path(sys.argv[2]) if len(sys.argv) > 2 else None

    session_id = None
    texts: list[str] = []
    tools: Counter[str] = Counter()
    failed_tools: Counter[str] = Counter()
    tokens = Counter()
    errors: list[str] = []

    for line in log.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            ev = json.loads(line)
        except json.JSONDecodeError:
            continue
        session_id = session_id or ev.get("sessionID")
        part = ev.get("part") or {}
        kind = ev.get("type")
        if kind == "text" and part.get("text"):
            texts.append(part["text"])
        elif kind == "tool_use":
            name = part.get("tool", "?")
            tools[name] += 1
            if (part.get("state") or {}).get("status") == "error":
                failed_tools[name] += 1
        elif kind == "step_finish":
            t = part.get("tokens") or {}
            tokens["input"] += t.get("input", 0)
            tokens["output"] += t.get("output", 0)
            tokens["reasoning"] += t.get("reasoning", 0)
        elif kind == "error":
            errors.append(json.dumps(ev.get("error", ev))[:500])

    log.with_suffix(".txt").write_text("\n\n---\n\n".join(texts), encoding="utf-8")
    if session_file and session_id:
        session_file.write_text(session_id, encoding="utf-8")

    print(f"[summary] session: {session_id}")
    print(f"[summary] tools: {dict(tools)}" + (f"  failed: {dict(failed_tools)}" if failed_tools else ""))
    print(f"[summary] tokens: {dict(tokens)}")
    for e in errors:
        print(f"[summary] ERROR: {e}")
    if texts:
        print("[summary] final message:\n" + texts[-1][-2000:])
    else:
        print("[summary] no assistant text in transcript")


if __name__ == "__main__":
    main()

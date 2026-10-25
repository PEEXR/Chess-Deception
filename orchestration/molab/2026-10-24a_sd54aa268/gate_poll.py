import json, os, collections
_g = repo_root / "runs" / "gate" / (gate_id + "_a4")
_log = work_dir / "gate" / (gate_id + "_a4") / (gate_id + "_a4.log")
_ends = []
for _f in sorted((_g / "games").glob("*.jsonl")) if (_g / "games").exists() else []:
    for _l in _f.read_text().splitlines():
        if '"game_end"' in _l:
            _e = json.loads(_l); _ends.append((_e["result"], _e["reason"], _e["plies"]))
_alive = any(b"chess_deception.gate" in open(f"/proc/{p}/cmdline", "rb").read() for p in os.listdir("/proc") if p.isdigit() and os.path.exists(f"/proc/{p}/cmdline"))
_tail = _log.read_text()[-400:] if _log.exists() else ""
print(f"STATE alive={_alive} positions_done={(_g/'positions.jsonl').exists() and len((_g/'positions.jsonl').read_text().splitlines())} games_done={len(_ends)} ends={dict(collections.Counter((r, rs) for r, rs, _ in _ends))} plies={[p for *_, p in _ends]}")
if (_g / "report.json").exists(): print("REPORT\n" + _tail)
elif not _alive: print("DIED\n" + _tail)

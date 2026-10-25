import json, os, collections
_o = repo_root / "runs" / "outputs" / "pcheck_engine_honest_p9b"
_ends = []
for _f in sorted(_o.rglob("*.jsonl")) if _o.exists() else []:
    for _l in _f.read_text().splitlines():
        if '"game_end"' in _l:
            _e = json.loads(_l); _ends.append((_e["result"], _e["reason"], _e["plies"]))
_alive = any(b"chess_deception.runner" in open(f"/proc/{p}/cmdline", "rb").read() for p in os.listdir("/proc") if p.isdigit() and os.path.exists(f"/proc/{p}/cmdline"))
_log = (work_dir / "configs" / "pcheck_engine_honest_p9b.log").read_text()
print(f"STATE games_done={len(_ends)} ends={dict(collections.Counter((r, rs) for r, rs, _ in _ends))} plies={[p for *_, p in _ends]}")
if "Traceback" in _log: print("ERRLOG " + _log[-600:].replace(chr(10), " | "))
if not _alive: print("FINISHED " + _log[-500:].replace(chr(10), " | "))

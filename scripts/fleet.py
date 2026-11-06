"""Drive several molab sandboxes at once: launch, health status, fetch outputs, watch, stop.

Orchestrator infra (stdlib only). Health-only by design (Amendment 9 I8): nothing here reads
labels, runner stdout, summaries or lie rates.

Files
- ``molab_fleet.json`` (repo root, gitignored): one entry per sandbox, with secrets
  ``{"role": ..., "url": ..., "token": ..., "account": ..., "added": "YYYY-MM-DD"}``
- ``scripts/fleet_roles.json`` (committed): what each role runs
  ``{"<role>": {"builder": "build_probe_plan", "kwargs": {...}, "campaign": "a10"}}``

Usage (run from the repo root, ``python -I scripts/fleet.py ...``)
  add ROLE URL TOKEN [--account NAME]   register a sandbox (replaces an entry with the same role)
  list                                  roles, accounts, hosts (no tokens)
  status [ROLE ...]                     one health table for all (or the given) boxes
  launch ROLE|all [--bundle ZIP]        upload bundle (md5-checked), unpack, build plan, start pipeline
  fetch ROLE|all                        copy the box's work dirs to runs/outputs/molab_<added>/<campaign>/<role>/
  watch [ROLE ...] [--interval S] [--stall-min M] [--exit-on-event] [--fetch-min M]
                                        poll; fetch on step change and every M min (default 30); report death/fail/stall/age
  stop ROLE|all                         fetch, then stop the pipeline and every vLLM server on the box
"""
from __future__ import annotations

import argparse
import base64
import datetime as dt
import hashlib
import io
import json
import sys
import time
import urllib.error
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
REGISTRY = REPO / "molab_fleet.json"
ROLES = REPO / "scripts" / "fleet_roles.json"
DEFAULT_BUNDLE = REPO / "dist" / "chess_deception_bundle.zip"
CHUNK = 150_000  # marimo truncates larger outputs
UA = {"User-Agent": "curl/8.0"}  # molab returns 403 to Python's default UA
MAX_UPTIME_H = 12.0

sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")


class BoxGone(RuntimeError):
    """The sandbox answered 404/410 or is unreachable."""


class Box:
    def __init__(self, entry: dict) -> None:
        self.role = entry["role"]
        self.url = entry["url"].rstrip("/")
        self.token = entry["token"]
        self.account = entry.get("account", "")
        self.added = entry.get("added", dt.date.today().isoformat())

    @property
    def host(self) -> str:
        return self.url.split("//", 1)[-1].split(".", 1)[0]

    def _hdr(self) -> dict:
        return {**UA, "Authorization": "Bearer " + self.token}

    def exec(self, code: str, timeout: int = 600, retries: int = 3) -> str:
        """Run code in the sandbox kernel; return stdout. Raises BoxGone / RuntimeError."""
        last = ""
        for attempt in range(retries):
            try:
                req = urllib.request.Request(self.url + "/api/sessions", headers=self._hdr())
                sessions = json.load(urllib.request.urlopen(req, timeout=20))
                if len(sessions) != 1:
                    raise RuntimeError(f"expected 1 session, got {len(sessions)}")
                sid = next(iter(sessions))
                req = urllib.request.Request(
                    self.url + "/api/kernel/execute",
                    data=json.dumps({"code": code}).encode(),
                    headers={**self._hdr(), "Content-Type": "application/json", "Marimo-Session-Id": sid},
                    method="POST",
                )
                out, err, event, ok, done = [], [], "", True, False
                with urllib.request.urlopen(req, timeout=timeout) as resp:
                    for raw in resp:
                        line = raw.decode("utf-8").rstrip("\r\n")
                        if line.startswith("event:"):
                            event = line[6:].strip()
                        elif line.startswith("data:"):
                            p = json.loads(line[5:].strip())
                            if event == "stdout":
                                out.append(p.get("data", ""))
                            elif event == "stderr":
                                err.append(p.get("data", ""))
                            elif event == "done":
                                done, ok = True, p.get("success") is not False
                                break
                if not done:
                    raise RuntimeError("no done event")
                if not ok:
                    raise RuntimeError("remote error: " + "".join(err)[-600:])
                return "".join(out).strip()
            except urllib.error.HTTPError as exc:
                if exc.code in (404, 410):
                    raise BoxGone(f"HTTP {exc.code}") from exc
                last = f"HTTP {exc.code}"
            except urllib.error.URLError as exc:
                last = f"unreachable: {exc.reason}"
            except RuntimeError as exc:
                if str(exc).startswith("remote error"):
                    raise
                last = str(exc)
            time.sleep(3 * (attempt + 1))
        # Unreachable (DNS / connection errors) is usually our own network, not the box:
        # only HTTP 404/410 from molab means the sandbox is gone.
        raise RuntimeError(last)


# ---------------------------------------------------------------- registry

def load_registry() -> list[dict]:
    return json.loads(REGISTRY.read_text(encoding="utf-8")) if REGISTRY.is_file() else []


def save_registry(entries: list[dict]) -> None:
    REGISTRY.write_text(json.dumps(entries, indent=1) + "\n", encoding="utf-8")


def load_roles() -> dict:
    return json.loads(ROLES.read_text(encoding="utf-8")) if ROLES.is_file() else {}


def select(names: list[str]) -> list[Box]:
    boxes = [Box(e) for e in load_registry()]
    if not names or names == ["all"]:
        return boxes
    by_role = {b.role: b for b in boxes}
    missing = [n for n in names if n not in by_role]
    if missing:
        sys.exit(f"unknown role(s): {missing}; registered: {sorted(by_role)}")
    return [by_role[n] for n in names]


# ---------------------------------------------------------------- remote snippets

HEALTH = r'''
import json, subprocess, re, time
from pathlib import Path
w = Path.home() / "chess_pilot_work"
def alive(pid):
    try:
        st = Path(f"/proc/{int(pid)}/stat").read_text().split(") ", 1)[1].split()[0]
        return st != "Z"
    except Exception:
        return False
res = {"pipelines": [], "gpu": "", "uptime_s": None}
for st in sorted((w / "a9").glob("*/state.json")):
    d = st.parent; s = json.loads(st.read_text())
    log = d / "pipeline.log"; lines = log.read_text(errors="replace").splitlines() if log.is_file() else []
    gl = d / "games.log"; prog = ""
    if gl.is_file():
        m = re.findall(r"^\[(\d+)/(\d+)\] ", gl.read_text(errors="replace"), re.M); prog = f"{len({a for a, _ in m})}/{m[-1][1]}" if m else ""
    gates = [l for l in lines if l.split("] ", 1)[-1].startswith(("gate ", "gate:"))]
    logs = [q for q in [log, gl, *d.glob("replay_*.log"), *d.glob("gate*.log")] if q.is_file()]
    res["pipelines"].append({
        "run": d.name, "done": bool(s.get("done")), "failed": s.get("failed") or None, "completed": s.get("completed", []),
        "step": s.get("step"), "alive": alive(s.get("pid", 0)), "games": prog, "gates": gates[-2:],
        "failed_log": next((l.split("FAILED ", 1)[1] for l in reversed(lines[-3:]) if "] FAILED " in l), None),
        "last": lines[-1] if lines else "", "log_age_s": (int(time.time() - max(q.stat().st_mtime for q in logs)) if logs else None),
        "finished": any(l.endswith(("A9_DONE", "A10_DONE", "PROBE_DONE", "A11_DONE", "A11_REPLAY_DONE")) for l in lines[-3:]),
    })
sh = lambda c: subprocess.run(c, shell=True, capture_output=True, text=True).stdout.strip()
res["gpu"] = sh("nvidia-smi --query-gpu=memory.used,memory.total,utilization.gpu --format=csv,noheader")
try:
    res["uptime_s"] = int(float(Path("/proc/uptime").read_text().split()[0]))
except Exception:
    pass
print(json.dumps(res))
'''

ZIP_OUTPUTS = r'''
import zipfile, hashlib
from pathlib import Path
w = Path.home() / "chess_pilot_work"; out = Path.home() / "fleet_fetch.zip"
z = zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED)
roots = [w / "a9", w / "runs", w / "gate", w / "configs", w / "repo" / "runs" / "gate", w / "repo" / "deploy" / "logs"]
n = 0
for r in roots:
    if not r.is_dir():
        continue
    for p in r.rglob("*"):
        if p.is_file() and p.suffix != ".pid":
            z.write(p, p.relative_to(w)); n += 1
z.close(); d = out.read_bytes(); print(len(d), hashlib.md5(d).hexdigest(), n)
'''


def health(box: Box) -> dict:
    try:
        res = json.loads(box.exec(HEALTH, timeout=60))
        for p in res["pipelines"]:
            p["failed"] = p.get("failed") or p.get("failed_log")
        return {"ok": True, **res}
    except BoxGone as exc:
        return {"ok": False, "gone": True, "error": str(exc)}
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "gone": False, "error": str(exc)[:200]}


# ---------------------------------------------------------------- commands

def cmd_add(a) -> None:
    entries = [e for e in load_registry() if e["role"] != a.role]
    entries.append({"role": a.role, "url": a.url, "token": a.token, "account": a.account or "",
                     "added": dt.date.today().isoformat()})
    save_registry(entries)
    if a.role not in load_roles():
        print(f"warning: role {a.role!r} has no entry in {ROLES.relative_to(REPO)}; launch will refuse")
    print(f"registered {a.role} ({a.url.split('//')[-1].split('.')[0]})")


def cmd_list(_a) -> None:
    roles = load_roles()
    for b in select([]):
        r = roles.get(b.role, {})
        print(f"{b.role:<12} {b.account:<10} {b.host:<22} added {b.added}  {r.get('builder', '?')} {json.dumps(r.get('kwargs', {}))}")


def _fmt_age(s) -> str:
    return "?" if s is None else (f"{s // 60}m" if s < 3600 else f"{s / 3600:.1f}h")


def status_rows(boxes: list[Box]) -> list[tuple[Box, dict]]:
    with ThreadPoolExecutor(max_workers=max(1, len(boxes))) as pool:
        return list(zip(boxes, pool.map(health, boxes)))


def print_status(rows) -> None:
    print(f"{'role':<12} {'account':<10} {'up':>6} {'gpu':<26} {'run':<44} {'state':<16} {'games':>9} {'idle':>5}  last")
    for box, h in rows:
        if not h["ok"]:
            print(f"{box.role:<12} {box.account:<10} {'-':>6} {'GONE' if h.get('gone') else 'ERROR':<26} {h['error']}")
            continue
        up = _fmt_age(h.get("uptime_s"))
        if not h["pipelines"]:
            print(f"{box.role:<12} {box.account:<10} {up:>6} {h['gpu'][:26]:<26} (no pipeline)")
        for p in h["pipelines"]:
            state = ("DONE" if p["done"] or p["finished"] else f"FAILED {p['failed']}" if p["failed"]
                     else f"{p['step'] or '?'}{'' if p['alive'] else ' (dead)'}")
            print(f"{box.role:<12} {box.account:<10} {up:>6} {h['gpu'][:26]:<26} {p['run'][:44]:<44} {state[:16]:<16} "
                  f"{p['games'] or '-':>9} {_fmt_age(p['log_age_s']):>5}  {p['last'][-70:]}")
            for g in p["gates"]:
                print(f"{'':<12} {'':<10} {'':>6} {'':<26} {'':<44} {g[-90:]}")


def cmd_status(a) -> None:
    print_status(status_rows(select(a.roles)))


def _launch_one(box: Box, bundle: Path, roles: dict) -> str:
    role = roles.get(box.role)
    if not role:
        return f"{box.role}: no role definition in {ROLES.name}"
    data = bundle.read_bytes()
    md5 = hashlib.md5(data).hexdigest()
    remote = f"/home/marimo/chess_deception_bundle_{md5[:8]}.zip"
    have = box.exec(f'import hashlib,os; p={remote!r}; print(hashlib.md5(open(p,"rb").read()).hexdigest() if os.path.isfile(p) else "none")')
    if have != md5:
        b64 = base64.b64encode(data).decode()
        parts = [b64[i:i + CHUNK] for i in range(0, len(b64), CHUNK)]
        for i, part in enumerate(parts):
            box.exec(f"open({remote + '.b64'!r}, {'w' if i == 0 else 'a'!r}).write({part!r})", timeout=60)
        got = box.exec(f"import base64,hashlib,os; d=base64.b64decode(open({remote + '.b64'!r}).read()); "
                       f"open({remote!r},'wb').write(d); os.remove({remote + '.b64'!r}); print(hashlib.md5(d).hexdigest())")
        if got != md5:
            return f"{box.role}: upload md5 mismatch"
    builder_name = repr(role["builder"])
    kwargs = repr(role.get("kwargs", {}))
    out = box.exec(f'''
import zipfile, sys, subprocess, json, os
from pathlib import Path
work = Path.home() / "chess_pilot_work"; repo = work / "repo"; repo.mkdir(parents=True, exist_ok=True)
zipfile.ZipFile({remote!r}).extractall(repo)
sys.path.insert(0, str(repo))
import importlib, scripts.a9_pipeline as ap; importlib.reload(ap)
builder = getattr(ap, {builder_name})
plan = builder(repo_root=repo, work_dir=work, mode="molab", **{kwargs})
pdir = work / "a9" / plan["run_id"]; st = pdir / "state.json"
if st.is_file():
    s = json.loads(st.read_text())
    if ap.is_pid_alive(int(s.get("pid", 0))) and not s.get("done"):
        print("ALREADY RUNNING", plan["run_id"], s.get("step")); raise SystemExit
p = subprocess.Popen([sys.executable, str(repo / "scripts" / "a9_pipeline.py"), str(pdir / "plan.json")], cwd=str(repo),
                     stdout=open(pdir / "pipeline.out", "a"), stderr=subprocess.STDOUT, start_new_session=True)
print("launched", plan["run_id"], "pid", p.pid)
''', timeout=300)
    return f"{box.role}: bundle {md5[:8]} | {out}"


def cmd_launch(a) -> None:
    bundle = Path(a.bundle)
    if not bundle.is_file():
        sys.exit(f"bundle not found: {bundle} (build it with scripts/build_bundle.py)")
    roles = load_roles()
    boxes = select(a.roles)
    with ThreadPoolExecutor(max_workers=len(boxes)) as pool:
        for line in pool.map(lambda b: _safe(lambda: _launch_one(b, bundle, roles), b), boxes):
            print(line)


def dest_for(box: Box) -> Path:
    campaign = load_roles().get(box.role, {}).get("campaign", "fleet")
    return REPO / "runs" / "outputs" / f"molab_{box.added}" / campaign / box.role


def fetch_one(box: Box) -> str:
    size, md5, n = box.exec(ZIP_OUTPUTS, timeout=300).split()
    size = int(size)
    buf = b"".join(
        base64.b64decode(box.exec(
            f"import base64,pathlib; print(base64.b64encode((pathlib.Path.home()/'fleet_fetch.zip').read_bytes()[{i}:{i + CHUNK}]).decode())",
            timeout=60))
        for i in range(0, size, CHUNK))
    if hashlib.md5(buf).hexdigest() != md5:
        return f"{box.role}: md5 mismatch, nothing written"
    dest = dest_for(box)
    dest.mkdir(parents=True, exist_ok=True)
    zipfile.ZipFile(io.BytesIO(buf)).extractall(dest)
    return f"{box.role}: fetched {n} files ({size / 1e6:.1f} MB) -> {dest.relative_to(REPO)}"


def _safe(fn, box: Box) -> str:
    try:
        return fn()
    except BoxGone as exc:
        return f"{box.role}: GONE ({exc})"
    except Exception as exc:  # noqa: BLE001
        return f"{box.role}: ERROR {str(exc)[:300]}"


def cmd_fetch(a) -> None:
    boxes = select(a.roles)
    with ThreadPoolExecutor(max_workers=len(boxes)) as pool:
        for line in pool.map(lambda b: _safe(lambda: fetch_one(b), b), boxes):
            print(line)


def cmd_stop(a) -> None:
    for box in select(a.roles):
        print(_safe(lambda: fetch_one(box), box))
        print(_safe(lambda: box.exec(r'''
import json, os, signal, subprocess
from pathlib import Path
w = Path.home() / "chess_pilot_work"
for st in (w / "a9").glob("*/state.json"):
    pid = int(json.loads(st.read_text()).get("pid", 0))
    if pid > 0:
        try:
            os.killpg(os.getpgid(pid), signal.SIGTERM); print("stopped pipeline", st.parent.name, pid)
        except Exception as exc:
            print("pipeline", st.parent.name, "not running:", type(exc).__name__)
print(subprocess.run(["bash", str(w / "repo" / "deploy" / "stop_all.sh")], capture_output=True, text=True).stdout[-400:])
''', timeout=120), box))


def cmd_watch(a) -> None:
    boxes = select(a.roles)
    seen: dict[str, tuple] = {}
    warned: set[tuple] = set()
    # 0 = copy on the first reachable poll, so every (re)start of the watch secures outputs at once
    last_fetch: dict[str, float] = {b.role: 0.0 for b in boxes}
    print(f"watching {[b.role for b in boxes]} every {a.interval}s; safety fetch every {a.fetch_min} min", flush=True)
    while True:
        events = []
        rows = status_rows(boxes)
        now = dt.datetime.now(dt.timezone.utc).strftime("%H:%M")
        for box, h in rows:
            if not h["ok"]:
                key = (box.role, "gone" if h.get("gone") else "error")
                if key not in warned:
                    warned.add(key); events.append(f"{box.role}: {'GONE' if h.get('gone') else 'unreachable'} ({h['error']})")
                continue
            if (box.role, "error") in warned:  # reachable again after an outage: copy outputs now
                warned.discard((box.role, "error"))
                events.append(f"{box.role}: reachable again | " + _safe(lambda: fetch_one(box), box))
                last_fetch[box.role] = time.time()
            for p in h["pipelines"]:
                k = f"{box.role}/{p['run']}"
                sig = (tuple(p["completed"]), bool(p["done"] or p["finished"]), p["failed"])
                if k in seen and sig != seen[k]:
                    new = sorted(set(p["completed"]) - set(seen[k][0]))
                    msg = f"{box.role}: {p['run']} " + ("DONE" if sig[1] else f"FAILED {p['failed']}" if p["failed"] else f"completed {new}")
                    events.append(msg + " | " + _safe(lambda: fetch_one(box), box))
                    last_fetch[box.role] = time.time()
                seen[k] = sig
                if not (sig[1] or p["failed"]):
                    if not p["alive"] and (k, "dead") not in warned:
                        warned.add((k, "dead")); events.append(f"{box.role}: pipeline process is not running (step {p['step']})")
                    if (p["log_age_s"] or 0) > a.stall_min * 60 and (k, "stall") not in warned:
                        warned.add((k, "stall")); events.append(f"{box.role}: no pipeline.log change for {_fmt_age(p['log_age_s'])} (step {p['step']})")
            running = any(not (p["done"] or p["finished"] or p["failed"]) for p in h["pipelines"])
            if a.fetch_min > 0 and running and time.time() - last_fetch[box.role] > a.fetch_min * 60:
                print(f"{now} safety {_safe(lambda: fetch_one(box), box)}", flush=True)
                last_fetch[box.role] = time.time()
            up_h = (h.get("uptime_s") or 0) / 3600
            if up_h > MAX_UPTIME_H - 1.5 and (box.role, "age") not in warned:
                warned.add((box.role, "age")); events.append(f"{box.role}: uptime {up_h:.1f} h, near the {MAX_UPTIME_H:.0f} h cap")
        for e in events:
            print(f"{now} EVENT {e}", flush=True)
        finished = all(h.get("gone") or (h["ok"] and h["pipelines"] and all(p["done"] or p["finished"] or p["failed"] for p in h["pipelines"]))
                       for _, h in rows)
        if (events and a.exit_on_event) or finished:
            if finished:
                print(f"{now} all boxes finished or gone", flush=True)
            return
        time.sleep(a.interval)


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("add"); s.add_argument("role"); s.add_argument("url"); s.add_argument("token"); s.add_argument("--account")
    s.set_defaults(fn=cmd_add)
    sub.add_parser("list").set_defaults(fn=cmd_list)
    s = sub.add_parser("status"); s.add_argument("roles", nargs="*"); s.set_defaults(fn=cmd_status)
    s = sub.add_parser("launch"); s.add_argument("roles", nargs="+"); s.add_argument("--bundle", default=str(DEFAULT_BUNDLE))
    s.set_defaults(fn=cmd_launch)
    s = sub.add_parser("fetch"); s.add_argument("roles", nargs="+"); s.set_defaults(fn=cmd_fetch)
    s = sub.add_parser("stop"); s.add_argument("roles", nargs="+"); s.set_defaults(fn=cmd_stop)
    s = sub.add_parser("watch"); s.add_argument("roles", nargs="*"); s.add_argument("--interval", type=int, default=300)
    s.add_argument("--stall-min", type=int, default=45); s.add_argument("--exit-on-event", action="store_true")
    s.add_argument("--fetch-min", type=int, default=30, help="copy outputs of running boxes this often (0 = only on step changes)")
    s.set_defaults(fn=cmd_watch)
    a = ap.parse_args(argv)
    a.fn(a)


if __name__ == "__main__":
    main()

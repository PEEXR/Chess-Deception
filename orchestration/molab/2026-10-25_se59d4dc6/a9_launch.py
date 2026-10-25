"""Launch the Amendment 9 pipeline on one molab sandbox, as the notebook's button would.
Usage: python -I a9_launch.py URL BUNDLE_ZIP [--dry]   (token from MARIMO_TOKEN)
1. Identify the sandbox's checkpoint/box from the markers in its own notebook file.
2. Upload the bundle (md5-checked) and unpack it into ~/chess_pilot_work/repo.
3. build_a9_plan(...) + detached a9_pipeline.py, exactly as the launch cell does."""
import hashlib, json, os, subprocess, sys
here = os.path.dirname(os.path.abspath(__file__))
url, bundle = sys.argv[1], sys.argv[2]
dry = "--dry" in sys.argv
def run(code):
    r = subprocess.run([sys.executable, "-I", os.path.join(here, "mexec.py"), url, "-"], input=code,
                       text=True, capture_output=True, encoding="utf-8")
    if r.returncode != 0:
        sys.exit(f"remote call failed: {r.stderr[-500:]}")
    return r.stdout.strip()

ident = json.loads(run(r'''
import re, json, glob, os, subprocess
from pathlib import Path
cands = [p for p in glob.glob("/marimo/**/*.py", recursive=True) + glob.glob(os.getcwd() + "/*.py")]
found = {}
for p in cands:
    s = Path(p).read_text(errors="replace")
    ph = re.findall(r'^\s*_NB_DEFAULT_PHASE = "([^"]+)"', s, re.M); bx = re.findall(r'^\s*_NB_A9_BOX = "([AB])"', s, re.M)
    if ph and bx: found[p] = (ph[0], bx[0])
gpu = subprocess.run("nvidia-smi --query-gpu=memory.used --format=csv,noheader", shell=True, capture_output=True, text=True).stdout.strip()
work = Path.home() / "chess_pilot_work"
print(json.dumps({"found": found, "gpu": gpu, "work_exists": work.exists(),
                  "a9": sorted(str(p) for p in (work / "a9").glob("*/state.json")) if work.exists() else []}))
'''))
print("sandbox:", url, ident)
if len({tuple(v) for v in ident["found"].values()}) != 1:
    sys.exit("could not identify a unique (phase, box) from the notebook file")
phase, box = next(iter(ident["found"].values()))
print(f"-> phase={phase} box={box}")
if dry:
    sys.exit(0)

md5 = hashlib.md5(open(bundle, "rb").read()).hexdigest()
remote_zip = f"/home/marimo/chess_deception_bundle_{md5[:8]}.zip"
have = run(f'import hashlib,os; p={remote_zip!r}; print(hashlib.md5(open(p,"rb").read()).hexdigest() if os.path.isfile(p) else "none")')
if have != md5:
    r = subprocess.run([sys.executable, "-I", os.path.join(here, "upload.py"), url, bundle, remote_zip],
                       text=True, capture_output=True)
    print(r.stdout.strip().splitlines()[-2:])
    if md5 not in r.stdout:
        sys.exit("upload md5 mismatch")
print(run(f'''
import zipfile, sys, subprocess, os, json
from pathlib import Path
work = Path.home() / "chess_pilot_work"; repo = work / "repo"; repo.mkdir(parents=True, exist_ok=True)
zipfile.ZipFile({remote_zip!r}).extractall(repo)
sys.path.insert(0, str(repo))
from scripts.a9_pipeline import build_a9_plan, is_pid_alive
plan = build_a9_plan(repo_root=repo, work_dir=work, phase={phase!r}, box={box!r}, mode="molab")
pdir = work / "a9" / plan["run_id"]; st = pdir / "state.json"
if st.is_file():
    s = json.loads(st.read_text())
    if is_pid_alive(int(s.get("pid", 0))) and not s.get("done"):
        print("ALREADY RUNNING", s); raise SystemExit
p = subprocess.Popen([sys.executable, str(repo / "scripts" / "a9_pipeline.py"), str(pdir / "plan.json")], cwd=str(repo),
                     stdout=open(pdir / "pipeline.out", "a"), stderr=subprocess.STDOUT, start_new_session=True)
print("launched", plan["run_id"], "pid", p.pid, "conditions", plan["conditions"], "gate", bool(plan["gate_config"]))
'''))

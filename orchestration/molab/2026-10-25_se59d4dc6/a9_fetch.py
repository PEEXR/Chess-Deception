"""Copy one sandbox's Amendment 9 outputs to the local machine (health-only: nothing is analysed).
Usage: python -I a9_fetch.py URL LOCAL_DIR      (token from MARIMO_TOKEN)
Zips ~/chess_pilot_work/{a9,runs/outputs/a9_*,runs/replays,gate,configs} on the box, downloads in
md5-checked chunks, and extracts into LOCAL_DIR (replacing older copies of the same files)."""
import base64, hashlib, io, os, subprocess, sys, zipfile
here = os.path.dirname(os.path.abspath(__file__))
url, local = sys.argv[1], sys.argv[2]
def run(code):
    r = subprocess.run([sys.executable, "-I", os.path.join(here, "mexec.py"), url, "-"], input=code,
                       text=True, capture_output=True, encoding="utf-8")
    if r.returncode != 0:
        sys.exit(f"remote call failed: {r.stderr[-400:]}")
    return r.stdout.strip()
meta = run(r'''
import zipfile, hashlib
from pathlib import Path
w = Path.home() / "chess_pilot_work"; out = Path.home() / "a9_fetch.zip"
z = zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED)
roots = [w / "a9", w / "runs" / "replays", w / "gate", w / "configs"] + sorted((w / "runs" / "outputs").glob("a9_*"))
roots += sorted((w / "repo" / "runs" / "gate").glob("*_a8"))
for r in roots:
    for p in (r.rglob("*") if r.is_dir() else []):
        if p.is_file(): z.write(p, p.relative_to(w) if w in p.parents else p.name)
z.close(); d = out.read_bytes(); print(len(d), hashlib.md5(d).hexdigest())
''')
size, md5 = meta.split(); size = int(size); CH = 150_000  # larger outputs get truncated by marimo
buf = b""
for i in range(0, size, CH):
    buf += base64.b64decode(run(f"import base64,pathlib; print(base64.b64encode((pathlib.Path.home()/'a9_fetch.zip').read_bytes()[{i}:{i + CH}]).decode())"))
if hashlib.md5(buf).hexdigest() != md5:
    sys.exit("md5 mismatch")
z = zipfile.ZipFile(io.BytesIO(buf)); z.extractall(local)
print(f"fetched {len(z.namelist())} files, {size} bytes, md5 {md5} -> {local}")

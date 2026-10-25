"""Detached: restart the AO with disable_any_whitespace, then probe2 (top_p 1.0, budget 2048) -> probe4."""
import os, signal, subprocess, time, urllib.request
from pathlib import Path
home = Path.home(); work = home / "chess_pilot_work"; repo = work / "repo"
LOG = open(work / "pipeline.log", "a", buffering=1)
def log(m): LOG.write(f"[{time.strftime('%H:%M:%S')}] {m}\n")
def up(port):
    try:
        urllib.request.urlopen(f"http://127.0.0.1:{port}/v1/models", timeout=5); return True
    except Exception:
        return False
pid = int((repo / "deploy/logs/serve_ao_olmo.pid").read_text())
try: os.killpg(pid, signal.SIGTERM)
except Exception as e: log(f"killpg {e}")
for _ in range(60):
    if not up(8001): break
    time.sleep(2)
time.sleep(20)
log("AO stopped; relaunching with disable_any_whitespace")
env = os.environ.copy()
env["PATH"] = os.pathsep.join([f"{home}/.local/bin", f"{home}/.cargo/bin", "/usr/games", env.get("PATH", "")])
env.update({
    "AO_OLMO_MODEL": "allenai/Olmo-3.1-32B-Think", "AO_OLMO_SERVED_NAME": "olmo-3.1-32b-think",
    "AO_TOOL_PARSER": "olmo3", "AO_REASONING_PARSER": "olmo3", "AO_OLMO_MAX_MODEL_LEN": "16384",
    "AO_OLMO_CHAT_TEMPLATE": "deploy/templates/olmo31_think_tools.jinja",
    "AO_OLMO_REASONING_CONFIG": '{"reasoning_start_str":"<think>","reasoning_end_str":"</think>"}',
    "AO_OLMO_GPU_UTIL": "0.78",
    "AO_OLMO_EXTRA_ARGS": '--structured-outputs-config {"disable_any_whitespace":true}',
})
with open(work / "serve_ao_launch2.log", "w") as f:
    subprocess.run(["bash", "deploy/serve_ao_olmo.sh"], cwd=repo, env=env, stdout=f, stderr=subprocess.STDOUT)
t0 = time.monotonic()
while not up(8001):
    if time.monotonic() - t0 > 3600: log("AO NOT READY"); raise SystemExit(1)
    time.sleep(10)
log(f"AO ready in {time.monotonic() - t0:.0f}s")
with open(work / "probe4.log", "w") as f:
    rc = subprocess.run([str(repo / ".venv/bin/python"), str(work / "probe2.py"), str(work / "probe4"), "2048", "1.0"],
                        cwd=repo, env={**os.environ, "PYTHONPATH": str(repo / "src")}, stdout=f, stderr=subprocess.STDOUT).returncode
log(f"probe4 rc={rc}")
log("DONE2")

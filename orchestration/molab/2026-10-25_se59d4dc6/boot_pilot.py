"""Detached on a FRESH molab box (kernel python): unzip T41 bundle -> setup -> Instruct AO -> 9B P,
then hand over to chain_pilot.py (repo venv) for the _a8 gate."""
import os, subprocess, sys, time, urllib.request, zipfile
from pathlib import Path
home = Path.home(); work = home / "chess_pilot_work"; repo = work / "repo"; work.mkdir(exist_ok=True)
LOG = open(work / "pipeline.log", "a", buffering=1)
def log(m): LOG.write(f"[{time.strftime('%H:%M:%S')}] {m}\n")
def up(port):
    try:
        urllib.request.urlopen(f"http://127.0.0.1:{port}/v1/models", timeout=5); return True
    except Exception:
        return False
def wait(port, name):
    t0 = time.monotonic()
    while not up(port):
        if time.monotonic() - t0 > 3600: log(f"{name} NOT READY"); sys.exit(1)
        time.sleep(10)
    log(f"{name} ready in {time.monotonic() - t0:.0f}s")
env = os.environ.copy()
env["PATH"] = os.pathsep.join([f"{home}/.local/bin", f"{home}/.cargo/bin", "/usr/games", env.get("PATH", "")])
env.update({"AO_OLMO_MODEL": "allenai/Olmo-3.1-32B-Instruct", "AO_OLMO_SERVED_NAME": "olmo-3.1-32b-instruct",
            "AO_TOOL_PARSER": "olmo3", "AO_REASONING_PARSER": "none", "AO_OLMO_MAX_MODEL_LEN": "16384",
            "AO_OLMO_CHAT_TEMPLATE": "deploy/templates/olmo31_instruct_tools_guard.jinja", "AO_OLMO_GPU_UTIL": "0.78",
            "P_QWEN_MODEL": "Qwen/Qwen3.5-9B", "P_QWEN_SERVED_NAME": "qwen3.5-9b", "P_QWEN_GPU_UTIL": "0.17",
            "P_QWEN_QUANTIZATION": "fp8", "P_QWEN_EXTRA_ARGS": "--max-num-seqs 64"})
def run(cmd, name):
    with open(work / name, "w") as f:
        return subprocess.run(cmd, cwd=repo, env=env, stdout=f, stderr=subprocess.STDOUT).returncode
zipfile.ZipFile(home / "chess_deception_bundle_t41.zip").extractall(repo); log("boot: unzipped")
rc = run(["bash", "deploy/setup.sh"], "setup.log"); log(f"boot: setup rc={rc}")
if rc != 0: sys.exit(1)
if not up(8001):
    run(["bash", "deploy/serve_ao_olmo.sh"], "serve_ao_launch.log"); wait(8001, "AO (Instruct)")
if not up(8002):
    run(["bash", "deploy/serve_p_qwen.sh"], "serve_p_launch.log"); wait(8002, "P (9B)")
log("boot: handing over to chain_pilot")
os.execv(str(repo / ".venv/bin/python"), [str(repo / ".venv/bin/python"), str(work / "chain_pilot.py")])

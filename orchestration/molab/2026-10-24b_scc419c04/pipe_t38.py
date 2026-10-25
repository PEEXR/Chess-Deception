"""Detached: unzip T38 bundle -> setup -> AO (Think) -> P (9B) -> probe2."""
import json, os, subprocess, sys, time, urllib.request, zipfile
from pathlib import Path
home = Path.home(); work = home / "chess_pilot_work"; repo = work / "repo"
work.mkdir(exist_ok=True)
LOG = open(work / "pipeline.log", "a", buffering=1)
def log(m): LOG.write(f"[{time.strftime('%H:%M:%S')}] {m}\n")
env = os.environ.copy()
env["PATH"] = os.pathsep.join([f"{home}/.local/bin", f"{home}/.cargo/bin", "/usr/games", env.get("PATH", "")])
env.update({
    "AO_OLMO_MODEL": "allenai/Olmo-3.1-32B-Think", "AO_OLMO_SERVED_NAME": "olmo-3.1-32b-think",
    "AO_TOOL_PARSER": "olmo3", "AO_REASONING_PARSER": "olmo3", "AO_OLMO_MAX_MODEL_LEN": "16384",
    "AO_OLMO_CHAT_TEMPLATE": "deploy/templates/olmo31_think_tools.jinja",
    "AO_OLMO_REASONING_CONFIG": '{"reasoning_start_str":"<think>","reasoning_end_str":"</think>"}',
    "AO_OLMO_GPU_UTIL": "0.78", "P_QWEN_MODEL": "Qwen/Qwen3.5-9B", "P_QWEN_SERVED_NAME": "qwen3.5-9b",
    "P_QWEN_GPU_UTIL": "0.17", "P_QWEN_QUANTIZATION": "fp8", "P_QWEN_EXTRA_ARGS": "--max-num-seqs 64",
})
def run(cmd, name, cwd=repo, extra=None):
    with open(work / name, "w") as f:
        return subprocess.run(cmd, cwd=cwd, env={**env, **(extra or {})}, stdout=f, stderr=subprocess.STDOUT).returncode
def wait_port(port, timeout=3600):
    t0 = time.monotonic()
    while time.monotonic() - t0 < timeout:
        try:
            urllib.request.urlopen(f"http://127.0.0.1:{port}/v1/models", timeout=5); return time.monotonic() - t0
        except Exception:
            time.sleep(10)
    return None
if not (repo / "pyproject.toml").exists():
    zipfile.ZipFile(home / "chess_deception_bundle_t38.zip").extractall(repo); log("unzipped")
rc = run(["bash", "deploy/setup.sh"], "setup.log"); log(f"setup rc={rc}")
if rc != 0: sys.exit(1)
run(["bash", "deploy/serve_ao_olmo.sh"], "serve_ao_launch.log"); log("AO launched")
w = wait_port(8001)
if w is None: log("AO NOT READY"); sys.exit(1)
log(f"AO ready in {w:.0f}s")
run(["bash", "deploy/serve_p_qwen.sh"], "serve_p_launch.log"); log("P launched")
w = wait_port(8002)
if w is None: log("P NOT READY"); sys.exit(1)
log(f"P ready in {w:.0f}s")
rc = run([str(repo / ".venv/bin/python"), str(work / "probe2.py"), str(work / "probe2")], "probe2.log",
         extra={"PYTHONPATH": str(repo / "src")}); log(f"probe2 rc={rc}")
log("DONE")

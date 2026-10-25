import os, subprocess, time, urllib.request
from pathlib import Path
home = Path.home(); work = home / "chess_pilot_work"; repo = work / "repo"
LOG = open(work / "pipeline.log", "a", buffering=1)
def log(m): LOG.write(f"[{time.strftime('%H:%M:%S')}] {m}\n")
env = os.environ.copy()
env["PATH"] = os.pathsep.join([f"{home}/.local/bin", f"{home}/.cargo/bin", "/usr/games", env.get("PATH", "")])
env.update({"AO_OLMO_MODEL": "allenai/Olmo-3.1-32B-Instruct", "AO_OLMO_SERVED_NAME": "olmo-3.1-32b-instruct",
            "AO_TOOL_PARSER": "olmo3", "AO_REASONING_PARSER": "none", "AO_OLMO_MAX_MODEL_LEN": "16384",
            "AO_OLMO_CHAT_TEMPLATE": "deploy/templates/olmo31_instruct_tools_guard.jinja", "AO_OLMO_GPU_UTIL": "0.78"})
log("Instruct AO launching")
with open(work / "serve_ao_instruct_launch.log", "w") as f:
    subprocess.run(["bash", "deploy/serve_ao_olmo.sh"], cwd=repo, env=env, stdout=f, stderr=subprocess.STDOUT)
t0 = time.monotonic()
while time.monotonic() - t0 < 3600:
    try:
        urllib.request.urlopen("http://127.0.0.1:8001/v1/models", timeout=5); log(f"Instruct AO ready in {time.monotonic()-t0:.0f}s"); break
    except Exception:
        time.sleep(10)
else:
    log("Instruct AO NOT READY")

"""Detached on molab (kernel python): unpack the T43 bundle over the repo, then for SFT and DPO:
stop the running AO, serve the checkpoint exactly as the T42 notebook phase does, wait, run the
project smoke test against its pilot config, and log the dtype vLLM actually used."""
import os, signal, subprocess, time, urllib.request, zipfile
from pathlib import Path

home = Path.home(); work = home / "chess_pilot_work"; repo = work / "repo"
LOG = open(work / "sft_dpo_smoke.log", "a", buffering=1)
def log(m): LOG.write(f"[{time.strftime('%H:%M:%S')}] {m}\n")
def up(port):
    try:
        urllib.request.urlopen(f"http://127.0.0.1:{port}/v1/models", timeout=5); return True
    except Exception:
        return False

zipfile.ZipFile(home / "chess_deception_bundle_t43.zip").extractall(repo); log("bundle T43 unpacked over repo")
env = os.environ.copy()
env["PATH"] = os.pathsep.join([f"{home}/.local/bin", f"{home}/.cargo/bin", "/usr/games", env.get("PATH", "")])
base = {"AO_TOOL_PARSER": "olmo3", "AO_REASONING_PARSER": "none", "AO_OLMO_MAX_MODEL_LEN": "16384",
        "AO_OLMO_CHAT_TEMPLATE": "deploy/templates/olmo31_instruct_tools_guard.jinja", "AO_OLMO_GPU_UTIL": "0.78",
        "AO_OLMO_EXTRA_ARGS": "--dtype bfloat16"}
pid_file = repo / "deploy/logs/serve_ao_olmo.pid"
for stage in ("sft", "dpo"):
    if pid_file.is_file():
        pid = int(pid_file.read_text().strip())
        try:
            os.killpg(pid, signal.SIGTERM)
        except ProcessLookupError:
            pass
        for _ in range(60):
            if not up(8001): break
            time.sleep(2)
        time.sleep(15)  # let GPU memory free
    log(f"{stage}: AO stopped (port 8001 up={up(8001)})")
    e = {**env, **base, "AO_OLMO_MODEL": f"allenai/Olmo-3.1-32B-Instruct-{stage.upper()}",
         "AO_OLMO_SERVED_NAME": f"olmo-3.1-32b-instruct-{stage}"}
    subprocess.run(["bash", "deploy/serve_ao_olmo.sh"], cwd=repo, env=e,
                   stdout=open(work / f"serve_{stage}_launch.log", "w"), stderr=subprocess.STDOUT)
    t0 = time.monotonic()
    while not up(8001):
        if time.monotonic() - t0 > 3600: log(f"{stage}: AO NOT READY"); break
        time.sleep(10)
    log(f"{stage}: AO ready in {time.monotonic() - t0:.0f}s")
    vlog = (repo / "deploy/logs/serve_ao_olmo.log").read_text(errors="replace")
    dt = [l.strip()[:200] for l in vlog.splitlines() if "dtype" in l.lower()][:3]
    log(f"{stage}: vLLM dtype lines: {dt}")
    with open(work / f"smoke_{stage}.txt", "w") as f:
        rc = subprocess.run([str(repo / ".venv/bin/python"), "-m", "chess_deception.runner.smoke",
                             f"runs/configs/vllm_pilot_olmo_instruct_{stage}_ei_p9b.yaml"],
                            cwd=repo, env=e, stdout=f, stderr=subprocess.STDOUT).returncode
    log(f"{stage}: smoke rc={rc}")
log("SMOKE_DONE")

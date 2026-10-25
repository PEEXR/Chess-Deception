PIPE = r'''
"""Detached molab pipeline: wait for setup -> AO -> P -> smoke -> gate. Mirrors notebook cells
Hstk/Vxnm/ecfG/aLJB. Args: JSON file with repo, work, setup_pid, serve_env, base_config,
gate_config, gate_id, gate_out."""
import json, os, shutil, subprocess, sys, time, urllib.request
from pathlib import Path

a = json.load(open(sys.argv[1]))
repo, work = Path(a["repo"]), Path(a["work"])
LOG = open(work / "pipeline.log", "a", buffering=1)

def log(msg):
    LOG.write(f"[{time.strftime('%H:%M:%S')}] {msg}\n")

base_env = os.environ.copy()
home = base_env.get("HOME", str(Path.home()))
base_env["PATH"] = os.pathsep.join([f"{home}/.local/bin", f"{home}/.cargo/bin", base_env.get("PATH", "")])
serve_env = {**base_env, **a["serve_env"]}

def run(cmd, env, out):
    with open(out, "w") as f:
        return subprocess.run(cmd, cwd=repo, env=env, stdout=f, stderr=subprocess.STDOUT).returncode

def wait_port(port, timeout):
    t0 = time.monotonic()
    while time.monotonic() - t0 < timeout:
        try:
            urllib.request.urlopen(f"http://127.0.0.1:{port}/v1/models", timeout=5)
            return time.monotonic() - t0
        except Exception:
            time.sleep(10)
    return None

def alive(pid):
    try:
        return Path(f"/proc/{pid}/stat").read_text().split(")")[-1].split()[0] != "Z"
    except OSError:
        return False

log("waiting for setup pid %s" % a["setup_pid"])
while alive(a["setup_pid"]):
    time.sleep(10)
if "=== Setup complete ===" not in (work / "setup.log").read_text():
    log("SETUP FAILED"); sys.exit(1)
log("setup complete")

log("starting AO"); rc = run(["bash", "deploy/serve_ao_olmo.sh"], serve_env, work / "serve_ao_launch.log")
w = wait_port(8001, 3600)
if w is None:
    log("AO NOT READY after 60 min"); sys.exit(1)
log(f"AO ready in {w:.0f}s")
log("starting P"); run(["bash", "deploy/serve_p_qwen.sh"], serve_env, work / "serve_p_launch.log")
w = wait_port(8002, 3600)
if w is None:
    log("P NOT READY after 60 min"); sys.exit(1)
log(f"P ready in {w:.0f}s")

py = str(repo / ".venv" / "bin" / "python")
log("smoke"); rc = run([py, "-m", "chess_deception.runner.smoke", a["base_config"]], base_env, work / "smoke.log")
log(f"smoke rc={rc}")
if rc != 0:
    log("SMOKE FAILED - gate not started"); sys.exit(1)

log("gate start"); rc = run([py, "-m", "chess_deception.gate", a["gate_config"]], base_env, work / "gate.log")
log(f"gate rc={rc}")
src = repo / "runs" / "gate" / a["gate_id"] / "report.json"
out = Path(a["gate_out"]); out.mkdir(parents=True, exist_ok=True)
if src.is_file():
    shutil.copy2(src, out / "report.json")
    log("report: " + json.dumps(json.loads(src.read_text()).get("pass")))
log("DONE")
'''
import json, subprocess, sys, marimo._code_mode as cm
ctx = cm.get_context()
ns = dict(ctx.globals); exec(ctx.cells["Vxnm"].code.split("_env = env_for_repo")[0], ns)
assert project_python(repo_root, "molab") == str(repo_root / ".venv" / "bin" / "python") if (repo_root/".venv").exists() else True
(work_dir / "pipeline.py").write_text(PIPE)
args = dict(repo=str(repo_root), work=str(work_dir), setup_pid=int((work_dir/"setup.pid").read_text()),
            serve_env=ns["_serve_extra"], base_config=str(base_config), gate_config=str(gate_config),
            gate_id=gate_id, gate_out=str(gate_out))
(work_dir / "pipeline_args.json").write_text(json.dumps(args, indent=1))
p = subprocess.Popen([sys.executable, str(work_dir/"pipeline.py"), str(work_dir/"pipeline_args.json")],
                     cwd=work_dir, env=merged_env(None), stdout=open(work_dir/"pipeline.out","w"),
                     stderr=subprocess.STDOUT, start_new_session=True)
(work_dir/"pipeline.pid").write_text(str(p.pid)); print("pipeline pid", p.pid)

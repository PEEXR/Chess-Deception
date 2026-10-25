import os, signal, time, subprocess
_pids = []
for _p in os.listdir("/proc"):
    if _p.isdigit():
        try:
            _c = open(f"/proc/{_p}/cmdline", "rb").read().replace(b"\0", b" ")
        except OSError:
            continue
        if b"vllm serve Qwen/Qwen3.5-9B" in _c:
            _pids.append(int(_p))
print("P pids", _pids)
for _pid in _pids:
    os.killpg(os.getpgid(_pid), signal.SIGTERM)
for _ in range(60):
    if subprocess.run("nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits", shell=True, capture_output=True, text=True).stdout.strip() < "80000" and not any(os.path.exists(f"/proc/{p}") for p in _pids):
        break
    time.sleep(1)
print("gpu after stop:", subprocess.run("nvidia-smi --query-gpu=memory.used --format=csv,noheader", shell=True, capture_output=True, text=True).stdout.strip())
_extra = dict(PHASES[settings["phase"]]["serve_env"])
_extra.update({"P_QWEN_MODEL": "Qwen/Qwen3.5-9B", "P_QWEN_SERVED_NAME": "qwen3.5-9b", "P_QWEN_GPU_UTIL": "0.17",
               "P_QWEN_QUANTIZATION": "fp8",
               "P_QWEN_EXTRA_ARGS": '--max-num-seqs 64 --structured-outputs-config {"enable_in_reasoning":true}'})
_r = run_capture(["bash", "deploy/serve_p_qwen.sh"], cwd=repo_root, env=env_for_repo(repo_root, settings["mode"], extra=_extra))
print(_r.returncode, _r.stdout[-400:], _r.stderr[-400:])

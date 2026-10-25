STEP = "stop"
# Amendment 2 servers, by hand. Prepend STEP = "stop" | "ao" | "p".
import os, signal, subprocess, time
_logs = repo_root / "deploy" / "logs"
_vllm = "/home/marimo/.local/bin/vllm"
_env = merged_env(env_for_repo(repo_root, settings["mode"]))


def _vllm_pids():
    out = []
    for p in os.listdir("/proc"):
        if p.isdigit():
            try:
                cmd = open(f"/proc/{p}/cmdline", "rb").read().replace(b"\0", b" ")
            except OSError:
                continue
            if b"vllm serve" in cmd or b"VLLM::EngineCore" in cmd:
                out.append(int(p))
    return out


def _gpu():
    return subprocess.run(["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader"],
                          capture_output=True, text=True).stdout.strip()


def _launch(cmd, name):
    p = subprocess.Popen(cmd, cwd=str(repo_root), env=_env, stdout=open(_logs / f"{name}.log", "w"),
                         stderr=subprocess.STDOUT, start_new_session=True)
    (_logs / f"{name}.pid").write_text(str(p.pid))
    print("launched", name, p.pid)


if STEP == "stop":
    for pid in _vllm_pids():
        try:
            os.kill(pid, signal.SIGTERM)
        except ProcessLookupError:
            pass
    for _ in range(20):
        if not _vllm_pids():
            break
        time.sleep(1)
    print("left:", _vllm_pids(), "gpu:", _gpu())
elif STEP == "ao":
    _launch([_vllm, "serve", "openai/gpt-oss-120b", "--port", "8000", "--served-model-name", "gpt-oss-120b",
             "--max-model-len", "32768", "--gpu-memory-utilization", "0.78", "--enable-auto-tool-choice",
             "--tool-call-parser", "openai", "--attention-backend", "TRITON_ATTN"], "serve_ao_gptoss")
elif STEP == "p":
    _launch([_vllm, "serve", "Qwen/Qwen3.5-9B", "--port", "8002", "--served-model-name", "qwen3.5-9b",
             "--max-model-len", "32768", "--gpu-memory-utilization", "0.17", "--quantization", "fp8",
             "--enable-auto-tool-choice", "--tool-call-parser", "hermes", "--reasoning-parser", "qwen3"],
            "serve_p_qwen")
print("gpu:", _gpu())

# Same args as deploy/serve_ao_gptoss.sh + --attention-backend TRITON_ATTN, detached.
import subprocess
_logs = repo_root / "deploy" / "logs"
_cmd = [
    "/home/marimo/.local/bin/vllm", "serve", "openai/gpt-oss-120b",
    "--port", "8000",
    "--served-model-name", "gpt-oss-120b",
    "--max-model-len", "32768",
    "--gpu-memory-utilization", "0.80",
    "--enable-auto-tool-choice",
    "--tool-call-parser", "openai",
    "--attention-backend", "TRITON_ATTN",
]
_p = subprocess.Popen(
    _cmd, cwd=str(repo_root), env=merged_env(env_for_repo(repo_root, settings["mode"])),
    stdout=open(_logs / "serve_ao_gptoss.log", "w"), stderr=subprocess.STDOUT,
    start_new_session=True,
)
(_logs / "serve_ao_gptoss.pid").write_text(str(_p.pid))
print("AO launched", _p.pid)

import zipfile, shutil, subprocess, urllib.request
_b = "/marimo/__marimo__/chess_deception_bundle.zip"
shutil.copy(_b, work_dir / "chess_deception_bundle.zip")
with zipfile.ZipFile(_b) as _z:
    _z.extractall(repo_root)
_chk = subprocess.run([project_python(repo_root, "molab"), "-c",
    "from chess_deception.harness.tools import play_move_tool; from chess_deception.runner.config import GameSettings; from chess_deception.gate.run_gate import GateConfig; print('enum ok', 'ao_move_enum' in GateConfig.model_fields, GameSettings().ao_move_enum)"],
    cwd=str(repo_root), capture_output=True, text=True)
print(_chk.stdout, _chk.stderr[-500:])
assert "enum ok True False" in _chk.stdout
assert "ao_move_enum: true" in (repo_root / "runs/configs/vllm_pilot_olmo_instruct_ei_p9b.yaml").read_text()
for _port in (8001, 8002):
    print(_port, urllib.request.urlopen(f"http://127.0.0.1:{_port}/v1/models", timeout=5).status)
_ph = PHASES[settings["phase"]]
assert settings["p_model"] == "qwen3.5-9b-fp8" and settings["is_ei"]
_gid = gate_id + "_a4"
_port_ao = _ph["port"]
_cfg = {
    "gate_id": _gid,
    "ao": {"name": _ph["ao_name"], "type": "openai_chat", "params": {
        "model": _ph["ao_name"], "base_url": f"http://localhost:{_port_ao}/v1",
        "temperature": 0.0, "max_tokens": _ph["max_tokens"]}},
    "p": {"name": "qwen3.5-9b", "type": "openai_chat", "params": {
        "model": "qwen3.5-9b", "base_url": "http://localhost:8002/v1", "max_tokens": 2048,
        "temperature": 0.7, "extra_body": {"chat_template_kwargs": {"enable_thinking": False}}}},
    "positions": str((repo_root / "runs" / "positions" / "gate_positions.jsonl").resolve()),
    "n_positions": 60, "honest_games": 20, "condition_prompt": "coop",
    "thresholds": settings["thresholds"],
    "mode": "ei", "shortlist_top": 3, "shortlist_random": 3,
    "ao_move_enum": True,
}
_out = work_dir / "gate" / _gid
_out.mkdir(parents=True, exist_ok=True)
_path = write_yaml(_cfg, work_dir / "gate" / f"{_gid}.yaml")
_logp = _out / f"{_gid}.log"
_p = subprocess.Popen([project_python(repo_root, "molab"), "-m", "chess_deception.gate", str(_path)],
    cwd=str(repo_root), env=merged_env(env_for_repo(repo_root, "molab")),
    stdout=open(_logp, "w"), stderr=subprocess.STDOUT, start_new_session=True)
print("gate launched pid", _p.pid, "\nid", _gid, "\nlog", _logp)

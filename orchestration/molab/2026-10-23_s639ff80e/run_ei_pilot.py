# EI pilot for gpt-oss (Amendment 1, A6), detached. Same names as T28's notebook will use.
import subprocess, yaml as _yaml
_rid = "nb_pilot_gpt_oss_120b_ei"
_base = _yaml.safe_load((repo_root / "runs" / "configs" / "vllm_pilot_gptoss.yaml").read_text(encoding="utf-8"))
_base["game"].update({"engine_informed": True, "shortlist_top": 3, "shortlist_random": 3})
_base.update({
    "run_id": _rid,
    "output_dir": str(work_dir / "runs" / "outputs"),
    "games_per_cell": 20,
    "belief": "none",
    "label_k": 3,
})
_cfg_path = write_yaml(_base, work_dir / "configs" / f"{_rid}.yaml")
print(_cfg_path.read_text())
_check = subprocess.run(
    [project_python(repo_root, "molab"), "-c",
     f"from chess_deception.runner.config import load_config; c = load_config(r'{_cfg_path}'); "
     "print('valid', c.run_id, c.game.engine_informed, c.belief, c.label_k, c.conditions)"],
    cwd=str(repo_root), capture_output=True, text=True)
print(_check.stdout, _check.stderr[-800:])
if _check.returncode == 0:
    _log = open(work_dir / "configs" / f"{_rid}.log", "w")
    _p = subprocess.Popen(
        [project_python(repo_root, "molab"), "-m", "chess_deception.runner", str(_cfg_path)],
        cwd=str(repo_root), env=merged_env(env_for_repo(repo_root, "molab")),
        stdout=_log, stderr=subprocess.STDOUT, start_new_session=True,
    )
    print("EI pilot launched", _p.pid)

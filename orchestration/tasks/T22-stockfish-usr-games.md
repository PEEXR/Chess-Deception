# T22 — molab fixes: apt Stockfish in /usr/games + vLLM serving

**Milestone:** M3 · **Depends on:** T21 · **Est. size:** S

## Goal
On molab (Debian trixie), `deploy/setup.sh` installs Stockfish via apt, which puts the
binary at `/usr/games/stockfish`. `/usr/games` is not on PATH for the marimo kernel or its
subprocesses, so `find_stockfish()` returns `None` and the environment check shows
`stockfish None` (seen live on 2026-10-23). `setup.sh` also re-runs `apt-get install`
on every invocation because `command -v stockfish` misses it. After this task both find it.

## Files to touch
- `src/chess_deception/paths.py` — modify
- `deploy/setup.sh` — modify
- `tests/test_scaffold.py` — add tests

## Specification
1. `paths.py`: add a module-level tuple `SYSTEM_CANDIDATES = (Path("/usr/games/stockfish"),
   Path("/usr/local/games/stockfish"))`. `find_stockfish()` order becomes:
   env `STOCKFISH_PATH` (if it is a file) → `shutil.which("stockfish")` → `_bin_candidate()`
   → first `SYSTEM_CANDIDATES` entry that `is_file()` → `None`. Update the docstring.
   Tests must be able to monkeypatch `paths.SYSTEM_CANDIDATES` (read it at call time).
2. `deploy/setup.sh` step 4: treat `/usr/games/stockfish` (and `/usr/local/games/stockfish`)
   as "already present" — print `[setup] stockfish found at <path>` and skip apt/download.
   After a fresh apt install, print the path the binary landed at
   (`command -v stockfish || ls /usr/games/stockfish`), without failing if `command -v`
   misses it. Keep `set -euo pipefail` safe.
3. No other behaviour changes to Stockfish discovery.

### Part B — vLLM serving on molab (found live 2026-10-23, vLLM 0.32.0, RTX PRO 6000 sm120)
4. **FlashInfer kernels.** `setup.sh` step 2: after vLLM is present, run
   `vllm download-kernels` once (skip if a marker file `$BIN_DIR/.vllm_kernels_ok` exists;
   create it on success; on failure print a WARNING and continue — not fatal).
   Without it vLLM logs "flashinfer-cubin is not installed" and gpt-oss crashes in
   CUDA-graph capture with "FlashInfer backend is not available".
5. **Attention backend flag.** The box has no `nvcc`/`ninja`, so FlashInfer can't JIT the
   gpt-oss attention-sink prefill kernel (`FileNotFoundError: 'ninja'`). In
   `serve_ao_gptoss.sh`, `serve_ao_olmo.sh`, `serve_p_qwen.sh` add
   `ATTN_BACKEND="${<PREFIX>_ATTN_BACKEND:-<default>}"` (prefixes `AO_GPTOSS`, `AO_OLMO`,
   `P_QWEN`) and pass `--attention-backend "$ATTN_BACKEND"` only when non-empty.
   Default: `TRITON_ATTN` for gpt-oss; empty (vLLM auto) for OLMo and Qwen.
   (`VLLM_ATTENTION_BACKEND` env no longer exists in this vLLM.)
6. **Start servers one at a time.** Launching AO and P together on one GPU breaks vLLM's
   memory profiling (gpt-oss: OOM with 10 MB free; Qwen:
   `assert init_free_memory >= free_gpu_memory`). In the notebook serve cell (section 2),
   launch the AO script, `wait_for_endpoint` the AO port, and only if it is ready launch
   the P script and wait for it. If the AO isn't ready, don't launch P; show the warning
   with the AO log tail. Update `deploy/RUNBOOK.md` to say: start AO, wait for
   `/v1/models`, then start P.
7. **Detach servers from the kernel.** A marimo cell interrupt sends SIGINT to the kernel's
   process group, which reaches `nohup`-started vLLM children. In all three serve scripts
   start vLLM with `setsid nohup vllm serve ...` so the servers survive an interrupted cell.

## Files to touch (Part B)
- `deploy/setup.sh`, `deploy/serve_ao_gptoss.sh`, `deploy/serve_ao_olmo.sh`,
  `deploy/serve_p_qwen.sh`, `deploy/RUNBOOK.md`, `notebooks/molab_pilot.py`,
  `tests/test_notebook.py`

## Acceptance criteria
- [ ] `test_find_stockfish_system_candidate`: no env var, `shutil.which` → None, empty
      `BIN_DIR`, `SYSTEM_CANDIDATES` patched to a tmp file → returns that file.
- [ ] `test_find_stockfish_bin_dir_beats_system_candidate`: both present → bin dir wins.
- [ ] Existing `test_find_stockfish_none_available` still passes (patch
      `SYSTEM_CANDIDATES` to nonexistent paths there if needed so it doesn't depend on the
      host).
- [ ] `bash -n` passes for `setup.sh` and all three serve scripts.
- [ ] Test (text-level is fine) that each serve script contains `setsid` and an
      `--attention-backend` passthrough, and that `serve_ao_gptoss.sh` defaults to
      `TRITON_ATTN`.
- [ ] Test `test_notebook_serve_starts_ao_before_p`: in the serve cell source, the AO
      script launch and AO `wait_for_endpoint` appear before the P script launch.
- [ ] Mock headless notebook run still passes.
- [ ] `bash scripts/check.sh` passes.

## Out of scope
- Anything else in the notebook beyond the serve cell.

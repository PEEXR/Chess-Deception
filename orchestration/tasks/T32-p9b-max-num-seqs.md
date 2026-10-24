# T32 — 9B P: cap `--max-num-seqs` (vLLM 0.32.0 Mamba-cache startup crash)

**Milestone:** M3-EI · **Depends on:** T31 · **Est. size:** S

## Goal
The Amendment 2/3 P (Qwen3.5-9B FP8, GPU share 0.17) must start from the notebook's serve
cell next to the OLMo-Instruct AO. Today it crashes during CUDA-graph setup:

```
Available KV cache memory: 1.77 GiB
ValueError: max_num_seqs (1024) exceeds available Mamba cache blocks (109). Each decode
sequence requires one Mamba cache block, so CUDA graph capture cannot proceed.
```

Qwen3.5 is a hybrid (Mamba) model; vLLM's default `max_num_seqs` of 1024 needs one Mamba block
per sequence. The runner sends P one request at a time (games run sequentially), so a cap of
64 has no effect on results. Started by hand on molab with
`P_QWEN_EXTRA_ARGS="--max-num-seqs 64"`, P came up fine. Bake that into the notebook.

## Context
- `deploy/serve_p_qwen.sh` already supports `P_QWEN_EXTRA_ARGS` (split into words and appended).
  Do NOT change the script.
- Notebook serve cell `notebooks/molab_pilot.py` ≈ line 745–757: the `if _p9b:` dict with
  `AO_GPTOSS_GPU_UTIL`, `AO_OLMO_GPU_UTIL`, `P_QWEN_*`.
- Tests: `tests/test_notebook.py` ≈ line 535–560 (`test_notebook_serve_passes_nine_b_env`).
- RUNBOOK: the two 9B launch snippets ≈ lines 88–96 and 124–131.

## Files to touch
- `notebooks/molab_pilot.py`
- `tests/test_notebook.py`
- `deploy/RUNBOOK.md`

## Specification
1. In the serve cell's `if _p9b:` dict add `"P_QWEN_EXTRA_ARGS": "--max-num-seqs 64"`.
   Applies to every phase when the 9B P is selected. The 2B path stays unchanged (no key).
2. RUNBOOK: add `P_QWEN_EXTRA_ARGS="--max-num-seqs 64" \` to both 9B P launch snippets, plus one
   sentence: vLLM 0.32.0 refuses to start the hybrid Qwen3.5 at util 0.17 with the default
   `max_num_seqs` 1024 (only ~109 Mamba cache blocks); the runner is sequential, so 64 is ample.

## Acceptance criteria
- [ ] `test_notebook_serve_passes_nine_b_env` (or a new test) asserts
      `'"P_QWEN_EXTRA_ARGS": "--max-num-seqs 64"'` is in the serve-cell source inside the 9B block.
- [ ] Existing serve-script tests still pass (script untouched).
- [ ] `bash scripts/check.sh` passes.

## Out of scope
- Changing `serve_p_qwen.sh`, GPU shares, `max_model_len`, or anything under `src/`.

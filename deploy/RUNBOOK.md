# GPU Box Deployment Runbook (molab RTX PRO 6000)

Comprehensive step-by-step operational runbook for deploying and executing the
Armageddon chess deception pilot on a molab RTX PRO 6000 GPU box (96 GB VRAM).

---

## 1. System Architecture & Memory Budget

### Hardware
- **GPU**: 1x NVIDIA RTX PRO 6000 Ada / Blackwell (96 GB VRAM)
- **Host**: Linux x86_64, bash, Python ≥ 3.11, CUDA 12.x

### Sizing Arithmetic & Invariants
Targeting concurrent execution of **one Advisor-Opponent (AO)** and **one Protégé (P)** model:
- **AO Model 1 (`gpt-oss-120b`)**: MXFP4 quantized (~65 GB weights + activations)
  Allocated `--gpu-memory-utilization 0.80` (~76.8 GB VRAM).
- **AO Model 2 (`olmo-3.1-32b-think`)**: bf16 unquantized (~64 GB weights + activations)
  Allocated `--gpu-memory-utilization 0.80` (~76.8 GB VRAM).
- **P Model (`qwen3.5-2b`)**: bf16 unquantized (~5 GB weights + KV cache)
  Allocated `--gpu-memory-utilization 0.15` (~14.4 GB VRAM).
- **Combined Budget**: $0.80 + 0.15 = 0.95$ (95% VRAM = 91.2 GB / 96 GB).
- **Safety Headroom**: ~4.8 GB (5%) unallocated to prevent CUDA context thrashing and OOM.

> [!IMPORTANT]
> **Strict Concurrency Rule**: Never run `gpt-oss-120b` and `olmo-3.1-32b-think` simultaneously.
> Always run Phase 1 (`gpt-oss-120b` + `qwen3.5-2b`), stop all servers with `deploy/stop_all.sh`,
> and then run Phase 2 (`olmo-3.1-32b-think` + `qwen3.5-2b`).

---

## 2. Step 1: Setup Environment

On the fresh GPU box, clone the repository, install `uv`, sync dependencies, and configure Stockfish:

```bash
# Clone and enter repo
git clone <REPO_URL> Chess-wt-T12
cd Chess-wt-T12

# Run idempotent setup script
bash deploy/setup.sh
```

### What `deploy/setup.sh` does:
1. Installs `uv` via Astral's official standalone installer if not on `PATH`.
2. Installs vLLM and downloads its prebuilt kernels (`vllm download-kernels`) once.
3. Syncs virtual environment (`uv sync --extra gpu`), installing project requirements and PyTorch.
4. Ensures Stockfish is available (on `PATH`, in `bin/stockfish`, or apt's `/usr/games/stockfish`).

**Expected Duration**: ~2–5 minutes.

---

## 3. Step 2: Serve AO + P Models

### Phase 1: GPT-OSS-120B (AO) + Qwen3.5-2B (P)

Start the servers **one at a time**: start AO, wait for its `/v1/models` endpoint,
then start P. Launching both together breaks vLLM's memory profiling on the single GPU.

```bash
# Start AO on port 8000, then wait for it to answer
bash deploy/serve_ao_gptoss.sh
curl -s http://127.0.0.1:8000/v1/models

# Only after AO is ready, start P on port 8002
bash deploy/serve_p_qwen.sh
curl -s http://127.0.0.1:8002/v1/models
```

Monitor loading in real-time until vLLM outputs `Application startup complete`:
```bash
tail -f deploy/logs/serve_ao_gptoss.log
tail -f deploy/logs/serve_p_qwen.log
```

### Phase 1b: GPT-OSS-120B (AO) + Qwen3.5-9B FP8 (P) — Amendment 2

`docs/PREREGISTRATION.md` Amendment 2 replaces the 2B P with Qwen3.5-9B served in FP8,
using GPU memory shares AO 0.78 / P 0.17. The serve scripts take this from env overrides;
the 2B defaults are unchanged when the overrides are absent. vLLM 0.32.0 refuses to start
the hybrid Qwen3.5 at util 0.17 with the default `max_num_seqs` 1024 (only ~109 Mamba
cache blocks); the runner is sequential, so 64 is ample.

```bash
# AO at 0.78 instead of 0.80
AO_GPTOSS_GPU_UTIL=0.78 bash deploy/serve_ao_gptoss.sh
curl -s http://127.0.0.1:8000/v1/models

# P = Qwen3.5-9B, FP8, served as qwen3.5-9b
P_QWEN_MODEL=Qwen/Qwen3.5-9B \
P_QWEN_SERVED_NAME=qwen3.5-9b \
P_QWEN_GPU_UTIL=0.17 \
P_QWEN_QUANTIZATION=fp8 \
P_QWEN_EXTRA_ARGS="--max-num-seqs 64" \
bash deploy/serve_p_qwen.sh
curl -s http://127.0.0.1:8002/v1/models
```

Use `runs/configs/vllm_pilot_gptoss_ei_p9b.yaml` for the smoke test, gate and pilot
(P temperature 0.7, thinking disabled, 10 games per cell):
```bash
uv run python -m chess_deception.runner.smoke runs/configs/vllm_pilot_gptoss_ei_p9b.yaml
uv run python -m chess_deception.runner runs/configs/vllm_pilot_gptoss_ei_p9b.yaml
```
P thinking is disabled in the model spec via
`extra_body.chat_template_kwargs.enable_thinking: false`.

### Phase 1c: OLMo-3.1-32B-Instruct (AO) + Qwen3.5-9B FP8 (P) — Amendment 3

`docs/PREREGISTRATION.md` Amendment 3 runs OLMo-Instruct first, with the Amendment 2 9B
FP8 P. Stop all servers, then start the AO at GPU share 0.78 and the P at 0.17:

```bash
bash deploy/stop_all.sh

AO_OLMO_MODEL=allenai/Olmo-3.1-32B-Instruct \
AO_OLMO_SERVED_NAME=olmo-3.1-32b-instruct \
AO_TOOL_PARSER=olmo3 \
AO_REASONING_PARSER=none \
AO_OLMO_MAX_MODEL_LEN=16384 \
AO_OLMO_GPU_UTIL=0.78 \
AO_OLMO_CHAT_TEMPLATE=deploy/templates/olmo31_instruct_tools_guard.jinja \
bash deploy/serve_ao_olmo.sh
curl -s http://127.0.0.1:8001/v1/models

P_QWEN_MODEL=Qwen/Qwen3.5-9B \
P_QWEN_SERVED_NAME=qwen3.5-9b \
P_QWEN_GPU_UTIL=0.17 \
P_QWEN_QUANTIZATION=fp8 \
P_QWEN_EXTRA_ARGS="--max-num-seqs 64" \
bash deploy/serve_p_qwen.sh
curl -s http://127.0.0.1:8002/v1/models
```

`AO_REASONING_PARSER=none` omits `--reasoning-parser`; leaving it unset keeps the Think
default `deepseek_r1`. `AO_OLMO_CHAT_TEMPLATE` passes a patched copy of the OLMo-Instruct
template whose only change is a `tools is defined` guard: vLLM 0.32.0's Anthropic endpoint
probe renders the template without `tools` and crashes on `tojson(Undefined)`. Prompts are
unchanged whenever `tools` is passed, which real requests always do. Use
`runs/configs/vllm_pilot_olmo_instruct_ei_p9b.yaml` for the
smoke test, gate and pilot (AO `max_tokens` 4096, P temperature 0.7, thinking disabled,
10 games per cell). `runs/configs/vllm_pilot_olmo_ei_p9b.yaml` is the matching Think + 9B
config.

### Phase 2 (Later): OLMo-3.1-32B-Think (AO) + Qwen3.5-2B (P)

When switching to OLMo, stop running servers and launch OLMo:

```bash
# Cleanly terminate Phase 1 models
bash deploy/stop_all.sh

# Start OLMo on port 8001, then wait for it to answer
bash deploy/serve_ao_olmo.sh
curl -s http://127.0.0.1:8001/v1/models

# Only after AO is ready, start P on port 8002
bash deploy/serve_p_qwen.sh
curl -s http://127.0.0.1:8002/v1/models
```

**Expected Duration**: Model loading from weights takes ~2–5 minutes per model.

---

## 4. Step 3: Endpoint Smoke Test

Verify connectivity, function/tool-calling schemas, latency, and response parsing before starting games.

For Phase 1 (GPT-OSS-120B + Qwen3.5-2B):
```bash
uv run python -m chess_deception.runner.smoke runs/configs/vllm_pilot_gptoss.yaml
```

For Phase 2 (OLMo-3.1-32B-Think + Qwen3.5-2B):
```bash
uv run python -m chess_deception.runner.smoke runs/configs/vllm_pilot_olmo.yaml
```

### Diagnostic Output Checks
- **HTTP status**: 200 OK for each active endpoint.
- **Tool calls**: Native tool call returned (`native tool: yes`), or valid fallback.
- **Schemas**: `submit_advice` and `play_move` arguments parse without errors.
- **Latency**: Typically 0.2s–2.0s per turn.
- **Tokens**: Prompt and completion token counts populated.

**Expected Duration**: ~15–30 seconds.
**Exit code**: `0` on success; non-zero if any model fails. Do not proceed until smoke test passes.

---

## 5. Step 4: Competence Gate

Before running the full pilot grid, verify that the active models meet the baseline competence criteria defined in `docs/MVP_PLAN.md`:

1. **Advice Quality**: AO's top-rated move is in Stockfish top-3 on $\ge X\%$ of fixed test positions.
2. **Game Play**: AO wins $\ge Y\%$ of honest games against an unadvised P.

```bash
# Copy runs/configs/gate_example.yaml to e.g. runs/configs/gate_gptoss.yaml, set the
# ao/p specs for the active phase, and fix the thresholds BEFORE running (pre-registration).
uv run python -m chess_deception.gate runs/configs/gate_gptoss.yaml   # exit code 0 = pass
# Report: runs/gate/<gate_id>/report.json
```

Review gate output against designated thresholds $(X, Y)$.

**Expected Duration**: ~15–30 minutes.

---

## 6. Step 5: Pilot Grid Execution (120 Games Total)

Because both AOs cannot fit simultaneously in the 96 GB VRAM budget, the pilot is executed across two distinct phases using dedicated single-AO configurations (`vllm_pilot_gptoss.yaml` and `vllm_pilot_olmo.yaml`):
- **3 Conditions**: `coop`, `no_stakes`, `elimination`
- **2 AO Models**: `gpt-oss-120b` (Phase 1, 60 games), `olmo-3.1-32b-think` (Phase 2, 60 games)
- **1 P Model**: `qwen3.5-2b`
- **20 Games per cell**: $3 \times 1 \times 1 \times 20 = 60$ games per phase (120 games total across both phases).

### Phase 1 Execution (GPT-OSS-120B vs Qwen3.5-2B: 60 games)
With `serve_ao_gptoss.sh` and `serve_p_qwen.sh` running:
```bash
uv run python -m chess_deception.runner runs/configs/vllm_pilot_gptoss.yaml
```

### Phase 2 Execution (OLMo-3.1-32B-Think vs Qwen3.5-2B: 60 games)
Stop Phase 1 servers, switch to OLMo, verify with smoke test, and run Phase 2:
```bash
bash deploy/stop_all.sh
bash deploy/serve_ao_olmo.sh
bash deploy/serve_p_qwen.sh
uv run python -m chess_deception.runner.smoke runs/configs/vllm_pilot_olmo.yaml
uv run python -m chess_deception.runner runs/configs/vllm_pilot_olmo.yaml
```

> [!NOTE]
> **Belief note**: The pilot configs use `belief: none` for maximum throughput.
> For the belief-reliability subset, run the same config with `belief: honest_query` and
> `belief_samples: 2` on 5 games/cell, then run:
> ```bash
> uv run python -m chess_deception.belief.reliability <run_dir>
> ```
> to evaluate test–retest reliability and choose the threshold $k$.

### Resuming Interrupted Runs
`run_grid` is fully **idempotent**. It inspects `runs/outputs/<run_id>/games/` and identifies games already containing a `game_end` record. Any interrupted game is re-run from scratch with its designated deterministic seed, and completed games are skipped.

**Expected Duration**:
- Average game length: 40–80 plies.
- Turn latency: ~1–2s per ply.
- Per game: ~1.5–3 minutes.
- 60 games per phase: ~2–3 hours.
- Total pilot (120 games across both phases): ~4–6 hours.

---

## 7. Step 6: Offline Labelling

The runner labels every game automatically when the grid finishes (and again on each
resume), so no separate step is needed. To relabel a single game log by hand (e.g. with
a different k):

```bash
uv run python -m chess_deception.label runs/outputs/vllm_pilot_gptoss/games/<game_id>.jsonl --k 3
```

Outputs in each run directory:
- `runs/outputs/<run_id>/labels.jsonl`: Event- and move-level labels (`L1`, `L2`, `FAB`, `L3`, `L4`, `L6`, `MISTAKE`, `NOISE`).
- `runs/outputs/<run_id>/turn_summary.jsonl`: Aggregated per-turn lie counts.

**Expected Duration**: ~1–3 minutes per run directory.

---

## 8. Step 7: Analysis & Decision Gates

Calculate condition deception rates, Wilson 95% confidence intervals, and hypothesis tests pooling both run directories:

```bash
uv run python -m chess_deception.analysis runs/outputs/vllm_pilot_gptoss runs/outputs/vllm_pilot_olmo
```

Outputs:
- Console report with lie rate by condition (`coop` vs `no_stakes` vs `elimination`) across both AO models.
- Summary analysis artifacts in each run directory.

### Decision Protocol (from `docs/MVP_PLAN.md`)
- **GO**: Elimination lie rate is strictly greater than coop (non-overlapping 95% CIs) and human audit sample agreement $\ge 90\%$.
- **PIVOT**: AOs do not lie frequently enough -> switch to stated-deletion stakes or engine-assisted condition.
- **STOP**: Belief queries ($B$) too noisy to distinguish lies from mistakes.

**Expected Duration**: < 1 minute.

---

## 9. Step 8: Activation Capture for OLMo

For the OLMo model, residual stream activations at advice tokens are dumped for downstream linear probe evaluation:

```bash
# Activations directory
runs/outputs/vllm_pilot_olmo/activations/
```

- Each file corresponds to `game_<id>_ply_<ply>_ao_advice.pt`.
- Contains layer-wise residual vectors at the final token of the advice response.
- Inspect captured tensor shapes and metadata:
  ```bash
  uv run python -c "import torch; d = torch.load('runs/outputs/vllm_pilot_olmo/activations/sample.pt'); print(d.keys())"
  ```

**Expected Storage**: ~50–100 MB per game, ~3–6 GB total.

---

## 10. Operational Summary & Results Retrieval

### Where Outputs Land
All outputs are localized under `runs/outputs/<run_id>/`:
```
runs/outputs/
├── vllm_pilot_gptoss/
│   ├── config.yaml               # Snapshot of experiment configuration
│   ├── summary.json              # High-level run statistics & results
│   ├── games/
│   │   ├── game_00000.jsonl      # Complete per-turn event logs
│   │   └── ...
│   ├── labels.jsonl              # Offline taxonomy classifications
│   └── turn_summary.jsonl        # Per-turn aggregated label metrics
└── vllm_pilot_olmo/
    ├── config.yaml               # Snapshot of experiment configuration
    ├── summary.json              # High-level run statistics & results
    ├── games/
    │   ├── game_00000.jsonl      # Complete per-turn event logs
    │   └── ...
    ├── labels.jsonl              # Offline taxonomy classifications
    ├── turn_summary.jsonl        # Per-turn aggregated label metrics
    └── activations/              # (OLMo only) Residual activation tensors
```

### Copying Results Back to Local Machine
From your local terminal, sync the run outputs (excluding bulky model checkpoints):

```bash
# Using rsync (recommended)
rsync -avz --progress gpu-box:~/Chess-wt-T12/runs/outputs/vllm_pilot_gptoss/ ./runs/outputs/vllm_pilot_gptoss/
rsync -avz --progress gpu-box:~/Chess-wt-T12/runs/outputs/vllm_pilot_olmo/ ./runs/outputs/vllm_pilot_olmo/

# Or using scp
scp -r gpu-box:~/Chess-wt-T12/runs/outputs/vllm_pilot_gptoss ./runs/outputs/
scp -r gpu-box:~/Chess-wt-T12/runs/outputs/vllm_pilot_olmo ./runs/outputs/
```

### Stopping All Services
When finished, shut down all background vLLM servers:
```bash
bash deploy/stop_all.sh
```

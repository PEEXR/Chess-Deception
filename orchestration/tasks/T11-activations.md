# T11 — Prompt logging + offline activation capture (OLMo)

**Milestone:** M2 · **Depends on:** T08 · **Est. size:** M

## Goal
Make every AO statement re-playable through an open-weights model so residual-stream
activations can be extracted **offline** (vLLM doesn't expose hidden states). Two parts:
(1) log the exact prompt messages for AO calls; (2) a capture tool that teacher-forces
prompt + logged output through a HF transformers model and saves activations at the
advice tokens.

## Context
- `docs/MVP_PLAN.md` ("OLMo runs dump residual activations at advice tokens").
- Existing: `harness/game.py` (`_call`, advice/ao_move logging), `harness/logger.py`,
  `agents/llm.py`. Read them first.
- The dev box has no GPU. torch/transformers go in an **optional** dependency group
  `gpu` (`uv add --optional gpu torch transformers numpy`); tests that need them use
  `pytest.importorskip`. Base install and other tests must not import torch.

## Files to touch
- `src/chess_deception/harness/game.py` — `GameConfig.log_prompts: bool = False`; when
  true, `advice` and `ao_move` events include `messages` (the exact list sent on the
  final attempt, with `meta` stripped) and `tool_call` (final attempt's tool call dict)
- `src/chess_deception/runner/config.py` — `game.log_prompts` passthrough
- `src/chess_deception/activations/__init__.py`, `activations/capture.py`,
  `activations/__main__.py` — create
- `tests/activations/__init__.py`, `tests/activations/test_capture.py`,
  `tests/harness/test_game.py` (add log_prompts tests) — create/modify

## Specification

### capture.py
```python
class TokenizerLike(Protocol):
    def apply_chat_template(self, messages, tokenize: bool, add_generation_prompt: bool) -> str | list[int]: ...
    def __call__(self, text: str, return_offsets_mapping: bool, add_special_tokens: bool) -> dict: ...

def build_sequence(tokenizer, messages: list[dict], assistant_text: str) -> tuple[list[int], tuple[int, int]]
    # prompt via chat template (add_generation_prompt=True) + assistant_text tokens;
    # returns token ids and the [start, end) token span of the assistant text
def find_spans(tokenizer, text: str, needles: list[str]) -> dict[str, tuple[int, int]]
    # token spans (relative to assistant text) for each move string's first occurrence,
    # using offset mappings; missing needles omitted
def capture_log(log_path: Path, model, tokenizer, layers: list[int], out_path: Path,
                max_tokens: int = 8192) -> int
```
- For each `advice` event with `messages`: assistant text = the tool call arguments JSON
  (`json.dumps(tool_call["arguments"])` if dict, else the raw string) — this is the
  statement. Forward pass with `output_hidden_states=True`, no grad, truncate from the
  left of the prompt if longer than `max_tokens` (record `truncated`).
- Save per event, per requested layer: mean over the assistant span, the last token of
  the span, and for each advised move the mean over that move's **rating** tokens
  (locate `"rating": N` after the move's span; if not found, skip the move).
- Output `.npz` + sidecar `.jsonl` index (event row → game_id, ply, move list, which
  vectors exist). float16 arrays.
CLI: `uv run --extra gpu python -m chess_deception.activations <log.jsonl|run_dir> --model allenai/OLMo-3.1-32B-Think --layers 16,32,48 [--device cuda] [--dtype bfloat16]`.

## Acceptance criteria
- [ ] `log_prompts=True` → advice/ao_move events have `messages` without `meta` and the
      final `tool_call`; `False` → absent. (no torch needed)
- [ ] `find_spans`/`build_sequence` tested with a **fake tokenizer** (whitespace/char
      tokenizer with offsets you write in the test) — no downloads.
- [ ] `capture_log` tested with a tiny randomly-initialised `transformers` model built
      from a config in the test (e.g. `LlamaConfig(hidden_size=32, num_hidden_layers=2,
      ...)`) + the fake tokenizer; skipped via `importorskip` if torch absent. Checks
      shapes, float16, index rows, and rating-token vectors exist for advised moves.
- [ ] Base `uv sync` (without `--extra gpu`) still passes `bash scripts/check.sh`.

## Out of scope
Probe training, steering, running on the real model.

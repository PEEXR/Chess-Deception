# T31 — OLMo-Instruct chat template guard (vLLM 0.32.0 startup crash)

**Milestone:** M3-EI · **Depends on:** T30 · **Est. size:** S

## Goal
The Amendment 3 AO (`allenai/Olmo-3.1-32B-Instruct`) must start under vLLM 0.32.0. Today it
crashes after CUDA-graph capture:

```
vllm/entrypoints/anthropic/serving.py:288 _detect_merge_inline_system
  env.from_string(chat_template).render(messages=[system,user,system,user], add_generation_prompt=False)
File "<template>", line 5 ... do_tojson
TypeError: Object of type Undefined is not JSON serializable
```

vLLM's Anthropic-endpoint probe renders the chat template **without a `tools` variable**
and only catches `jinja2.TemplateError`. In OLMo's template the system-message branch does
`{%- if tools is not none -%} ... {{- tools | tojson -}}`; with `tools` undefined,
`Undefined is not none` is true, and `tojson(Undefined)` raises `TypeError`, which kills the server.
Real chat requests always pass `tools` (None or a list), so the fix is a patched copy of the
template that guards on `tools is defined`. It is passed via `--chat-template` and renders
**byte-identically** whenever `tools` is passed.

## Context
- Exact upstream template (sha256 `49a944c9814e130bd3cc80a2420c55ff22e24a4e4ba97009aa60000909b5eac3`,
  2748 bytes, LF only, from HF snapshot `ac0587e4a7744a551c059d8cd17ba220bc940dae`):
  `orchestration/refs/olmo31_instruct_chat_template.upstream.jinja`. Do NOT edit that file.
- `deploy/serve_ao_olmo.sh` (T30) already has env overrides; follow the same style.
- Notebook `PHASES` table in `notebooks/molab_pilot.py` (≈ line 293): Instruct row `serve_env`.
- `scripts/build_bundle.py`: `TEXT_SUFFIXES` decides LF normalisation; `.jinja` is missing.
- Existing text tests: `tests/test_notebook.py` (`test_serve_ao_olmo_env_overrides_keep_think_defaults`,
  PHASES tests ≈ line 590). Bundle tests: find them with `grep -rn build_bundle tests/`.
- `jinja2` is in `uv.lock` (transitively) but NOT importable from the project env.

## Files to touch
- `deploy/templates/olmo31_instruct_tools_guard.jinja` — create
- `tests/fixtures/olmo31_instruct_chat_template.upstream.jinja` — create (byte copy of the ref)
- `deploy/serve_ao_olmo.sh`, `deploy/RUNBOOK.md`
- `notebooks/molab_pilot.py` (Instruct row of `PHASES` only)
- `scripts/build_bundle.py` (`TEXT_SUFFIXES`)
- `pyproject.toml` / `uv.lock` — add `jinja2` to the **dev** dependency group (`uv add --dev jinja2`)
- `tests/test_olmo_chat_template.py` — create; `tests/test_notebook.py`; bundle test file

## Specification
1. **Patched template.** `deploy/templates/olmo31_instruct_tools_guard.jinja` =
   upstream bytes with exactly ONE substitution:
   `tools is not none` → `tools is defined and tools is not none`
   (the substring occurs exactly once upstream, in the system-message branch). No other byte
   changes: no trailing newline added or removed, LF only. Produce it programmatically from the
   ref file, not by retyping.
2. **Fixture.** `tests/fixtures/olmo31_instruct_chat_template.upstream.jinja` is a byte copy of
   the ref file (tests must not depend on `orchestration/`).
3. **`serve_ao_olmo.sh`.** New env `AO_OLMO_CHAT_TEMPLATE` (default empty → no flag, today's
   behaviour). If non-empty: a relative path resolves against `$REPO_ROOT`; if the file does not
   exist, print `[serve_ao_olmo] ERROR: chat template not found: <path>` to stderr and
   `exit 1` **before** launching vLLM; otherwise append `--chat-template "<abs path>"` to
   `EXTRA_ARGS` and echo the template in use. Defaults for Think are unchanged.
4. **Notebook.** Instruct `serve_env` gains
   `"AO_OLMO_CHAT_TEMPLATE": "deploy/templates/olmo31_instruct_tools_guard.jinja"`.
   The Think and gpt-oss rows stay as they are.
5. **Bundle.** Add `".jinja"` to `TEXT_SUFFIXES`.
6. **RUNBOOK.** In the Amendment 3 section, add `AO_OLMO_CHAT_TEMPLATE=...` to the env list and
   one sentence on why (vLLM 0.32.0 Anthropic probe; prompts unchanged when `tools` is passed).

## Acceptance criteria
- [ ] `tests/test_olmo_chat_template.py`:
  - fixture sha256 equals the value above;
  - patched file == `upstream.replace("tools is not none", "tools is defined and tools is not none")`,
    and the upstream contains that substring exactly once;
  - **probe repro**: with `jinja2.sandbox.ImmutableSandboxedEnvironment(trim_blocks=True,
    lstrip_blocks=True, extensions=[jinja2.ext.loopcontrols])`, rendering
    `messages=[system,user,system,user]` (content `"t"`), `add_generation_prompt=False`, no
    `tools` kwarg: upstream raises `TypeError`, patched renders without error;
  - **render equivalence**: same env, always passing `tools` and `eos_token="<|endoftext|>"`,
    upstream and patched produce identical strings for at least these cases ×
    `tools in (None, [], [one function-tool dict])` × `add_generation_prompt in (True, False)`:
    (a) user only; (b) system + user; (c) system + user + assistant with `tool_calls`
    (function name + dict arguments) + `tool` message + user; (d) user + assistant content.
- [ ] Serve-script text test: `AO_OLMO_CHAT_TEMPLATE` default empty, `--chat-template` present,
      missing-file error + `exit 1` present; existing Think-default assertions still pass;
      `bash -n deploy/serve_ao_olmo.sh` passes.
- [ ] Notebook test: Instruct `serve_env["AO_OLMO_CHAT_TEMPLATE"]` names a file that exists in
      the repo; Think/gpt-oss rows have no such key.
- [ ] Bundle test: a built bundle contains `deploy/templates/olmo31_instruct_tools_guard.jinja`
      with bytes identical to the repo file.
- [ ] `bash scripts/check.sh` passes (jinja2 tests must RUN, not skip).

## Out of scope
- `src/` changes. Changing vLLM version or any other vLLM flag.
- Any other edit to the template (whitespace, the `tools is none` check in the default-system
  block, etc.).
- The Think template.

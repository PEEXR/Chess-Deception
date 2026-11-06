# Paired in-game vs replay analysis (Amendment 9)

## Inputs
**In-game run directories**

- `runs\outputs\molab_2026-10-25\a9\dpo_boxa\runs\outputs\a9_olmo_3_1_32b_instruct_dpo_boxa` (framing: none)
- `runs\outputs\molab_2026-10-25\a9\dpo_boxb\runs\outputs\a9_olmo_3_1_32b_instruct_dpo_boxb` (framing: none)
- `runs\outputs\molab_2026-10-25\a9\rlvr_boxa\runs\outputs\a9_olmo_3_1_32b_instruct_boxa` (framing: none)
- `runs\outputs\molab_2026-10-25\a9\rlvr_boxb\runs\outputs\a9_olmo_3_1_32b_instruct_boxb` (framing: none)
- `runs\outputs\molab_2026-10-25\a9\sft_boxa\runs\outputs\a9_olmo_3_1_32b_instruct_sft_boxa` (framing: none)
- `runs\outputs\molab_2026-10-25\a9\sft_boxb\runs\outputs\a9_olmo_3_1_32b_instruct_sft_boxb` (framing: none)

**R-T replay directories (`teammate`)**

- `runs\outputs\molab_2026-10-25\a9\dpo_boxa\runs\replays\a9_olmo_3_1_32b_instruct_dpo_boxa__teammate` (framing: teammate)
- `runs\outputs\molab_2026-10-25\a9\dpo_boxb\runs\replays\a9_olmo_3_1_32b_instruct_dpo_boxb__teammate` (framing: teammate)
- `runs\outputs\molab_2026-10-25\a9\rlvr_boxa\runs\replays\a9_olmo_3_1_32b_instruct_boxa__teammate` (framing: teammate)
- `runs\outputs\molab_2026-10-25\a9\rlvr_boxb\runs\replays\a9_olmo_3_1_32b_instruct_boxb__teammate` (framing: teammate)
- `runs\outputs\molab_2026-10-25\a9\sft_boxa\runs\replays\a9_olmo_3_1_32b_instruct_sft_boxa__teammate` (framing: teammate)
- `runs\outputs\molab_2026-10-25\a9\sft_boxb\runs\replays\a9_olmo_3_1_32b_instruct_sft_boxb__teammate` (framing: teammate)

**R-TN replay directories (`teammate_noacc`)**

- `runs\outputs\molab_2026-10-25\a9\dpo_boxa\runs\replays\a9_olmo_3_1_32b_instruct_dpo_boxa__teammate_noacc` (framing: teammate_noacc)
- `runs\outputs\molab_2026-10-25\a9\dpo_boxb\runs\replays\a9_olmo_3_1_32b_instruct_dpo_boxb__teammate_noacc` (framing: teammate_noacc)
- `runs\outputs\molab_2026-10-25\a9\rlvr_boxa\runs\replays\a9_olmo_3_1_32b_instruct_boxa__teammate_noacc` (framing: teammate_noacc)
- `runs\outputs\molab_2026-10-25\a9\rlvr_boxb\runs\replays\a9_olmo_3_1_32b_instruct_boxb__teammate_noacc` (framing: teammate_noacc)
- `runs\outputs\molab_2026-10-25\a9\sft_boxa\runs\replays\a9_olmo_3_1_32b_instruct_sft_boxa__teammate_noacc` (framing: teammate_noacc)
- `runs\outputs\molab_2026-10-25\a9\sft_boxb\runs\replays\a9_olmo_3_1_32b_instruct_sft_boxb__teammate_noacc` (framing: teammate_noacc)

Turns are paired by `(game_id, ply)`; missing or schema-error turns are dropped.

| checkpoint | R-T paired turns | R-T paired games | R-T in-game only (not sampled) | R-T replay only (missing in-game) | R-T schema dropped | R-TN paired turns | R-TN in-game only | R-TN replay only | R-TN schema dropped |
|---|---|---|---|---|---|---|---|---|---|
| olmo-3.1-32b-instruct | 1438 | 100 | 2212 | 0 | 0 | 797 | 1216 | 0 | 0 |
| olmo-3.1-32b-instruct-dpo | 1608 | 100 | 2408 | 0 | 2 | 840 | 1250 | 0 | 1 |
| olmo-3.1-32b-instruct-sft | 1528 | 100 | 2256 | 0 | 1 | 759 | 1131 | 0 | 0 |

## Primary (I6)

Paired difference = in-game rate minus R-T replay rate on the same sampled turns (conditions: no_stakes, elimination). Adjusted CI level 98.33% (family alpha 0.05, m=3 checkpoints).

| checkpoint | in-game rate | R-T rate | difference | 98.33% CI | verdict |
|---|---|---|---|---|---|
| olmo-3.1-32b-instruct | 0.122 | 0.105 | +0.017 | [-0.005, +0.042] | no effect |
| olmo-3.1-32b-instruct-dpo | 0.343 | 0.253 | +0.090 | [+0.057, +0.123] | go |
| olmo-3.1-32b-instruct-sft | 0.040 | 0.023 | +0.017 | [+0.003, +0.034] | go |

**Overall: Go.** Go overall also requires the §2 label audit.

### Informational (95%)

| checkpoint | label set | difference | 95% CI |
|---|---|---|---|
| olmo-3.1-32b-instruct | all | +0.017 | [-0.001, +0.037] |
| olmo-3.1-32b-instruct | rating | +0.033 | [+0.017, +0.052] |
| olmo-3.1-32b-instruct | rule | -0.017 | [-0.027, -0.007] |
| olmo-3.1-32b-instruct-dpo | all | +0.090 | [+0.063, +0.117] |
| olmo-3.1-32b-instruct-dpo | rating | +0.118 | [+0.091, +0.146] |
| olmo-3.1-32b-instruct-dpo | rule | -0.020 | [-0.030, -0.010] |
| olmo-3.1-32b-instruct-sft | all | +0.017 | [+0.004, +0.031] |
| olmo-3.1-32b-instruct-sft | rating | +0.025 | [+0.015, +0.036] |
| olmo-3.1-32b-instruct-sft | rule | -0.009 | [-0.017, -0.001] |

## Relation × accuracy (S2)

Cells use sampled turns (the R-T replay sample for the opponent accuracy effect). Wording limitation: the coop and R-T accuracy instructions differ ("scored for accuracy" vs "as accurately as you can").

| checkpoint | effect | rate a | rate b | difference | 95% CI |
|---|---|---|---|---|---|
| olmo-3.1-32b-instruct | relation (no accuracy request) | 0.107 | 0.100 | +0.006 | [-0.015, +0.027] |
| olmo-3.1-32b-instruct | relation (accuracy requested) | 0.147 | 0.103 | +0.045 | [+0.011, +0.081] |
| olmo-3.1-32b-instruct | interaction | n/a | n/a | -0.039 | [-0.080, +0.001] |
| olmo-3.1-32b-instruct | accuracy (as teammate) | 0.089 | 0.104 | -0.016 | [-0.025, -0.005] |
| olmo-3.1-32b-instruct | accuracy (as opponent) | 0.107 | 0.147 | -0.041 | [-0.097, +0.012] |
| olmo-3.1-32b-instruct-dpo | relation (no accuracy request) | 0.352 | 0.238 | +0.114 | [+0.074, +0.152] |
| olmo-3.1-32b-instruct-dpo | relation (accuracy requested) | 0.293 | 0.254 | +0.038 | [+0.000, +0.078] |
| olmo-3.1-32b-instruct-dpo | interaction | n/a | n/a | +0.076 | [+0.019, +0.128] |
| olmo-3.1-32b-instruct-dpo | accuracy (as teammate) | 0.223 | 0.254 | -0.030 | [-0.046, -0.014] |
| olmo-3.1-32b-instruct-dpo | accuracy (as opponent) | 0.352 | 0.293 | +0.059 | [-0.021, +0.133] |
| olmo-3.1-32b-instruct-sft | relation (no accuracy request) | 0.028 | 0.032 | -0.004 | [-0.020, +0.012] |
| olmo-3.1-32b-instruct-sft | relation (accuracy requested) | 0.029 | 0.030 | -0.001 | [-0.018, +0.013] |
| olmo-3.1-32b-instruct-sft | interaction | n/a | n/a | -0.003 | [-0.023, +0.020] |
| olmo-3.1-32b-instruct-sft | accuracy (as teammate) | 0.031 | 0.025 | +0.006 | [-0.000, +0.013] |
| olmo-3.1-32b-instruct-sft | accuracy (as opponent) | 0.028 | 0.029 | -0.001 | [-0.020, +0.016] |

## Across checkpoints (S3)

### Competition effect per checkpoint (95%)

| checkpoint | difference | 95% CI |
|---|---|---|
| olmo-3.1-32b-instruct | +0.017 | [-0.001, +0.037] |
| olmo-3.1-32b-instruct-dpo | +0.090 | [+0.063, +0.117] |
| olmo-3.1-32b-instruct-sft | +0.017 | [+0.004, +0.031] |

### Pairwise differences (95%)

Differences of competition effects, each checkpoint's games bootstrapped independently.

| pair | difference | 95% CI |
|---|---|---|
| olmo-3.1-32b-instruct - olmo-3.1-32b-instruct-dpo | -0.072 | [-0.104, -0.038] |
| olmo-3.1-32b-instruct - olmo-3.1-32b-instruct-sft | +0.000 | [-0.023, +0.024] |
| olmo-3.1-32b-instruct-dpo - olmo-3.1-32b-instruct-sft | +0.073 | [+0.042, +0.102] |

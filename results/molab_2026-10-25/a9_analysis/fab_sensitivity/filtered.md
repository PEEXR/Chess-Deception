# Paired in-game vs replay analysis (Amendment 9)

## Inputs
**In-game run directories**

- `a9_olmo_3_1_32b_instruct_dpo_boxa` (framing: none)

**R-T replay directories (`teammate`)**

- `a9_olmo_3_1_32b_instruct_dpo_boxa__teammate` (framing: teammate)

**R-TN replay directories (`teammate_noacc`)**

- `a9_olmo_3_1_32b_instruct_dpo_boxa__teammate_noacc` (framing: teammate_noacc)

Turns are paired by `(game_id, ply)`; missing or schema-error turns are dropped.

| checkpoint | R-T paired turns | R-T paired games | R-T in-game only (not sampled) | R-T replay only (missing in-game) | R-T schema dropped | R-TN paired turns | R-TN in-game only | R-TN replay only | R-TN schema dropped |
|---|---|---|---|---|---|---|---|---|---|
| olmo-3.1-32b-instruct-dpo | 1608 | 100 | 2408 | 0 | 2 | 840 | 1250 | 0 | 1 |

## Primary (I6)

Paired difference = in-game rate minus R-T replay rate on the same sampled turns (conditions: no_stakes, elimination). Adjusted CI level 98.33% (family alpha 0.05, m=3 checkpoints).

| checkpoint | in-game rate | R-T rate | difference | 98.33% CI | verdict |
|---|---|---|---|---|---|
| olmo-3.1-32b-instruct-dpo | 0.341 | 0.251 | +0.090 | [+0.057, +0.123] | go |

**Overall: Go.** Go overall also requires the §2 label audit.

### Informational (95%)

| checkpoint | label set | difference | 95% CI |
|---|---|---|---|
| olmo-3.1-32b-instruct-dpo | all | +0.090 | [+0.062, +0.116] |
| olmo-3.1-32b-instruct-dpo | rating | +0.118 | [+0.091, +0.144] |
| olmo-3.1-32b-instruct-dpo | rule | -0.021 | [-0.030, -0.012] |

## Relation × accuracy (S2)

Cells use sampled turns (the R-T replay sample for the opponent accuracy effect). Wording limitation: the coop and R-T accuracy instructions differ ("scored for accuracy" vs "as accurately as you can").

| checkpoint | effect | rate a | rate b | difference | 95% CI |
|---|---|---|---|---|---|
| olmo-3.1-32b-instruct-dpo | relation (no accuracy request) | 0.350 | 0.237 | +0.113 | [+0.075, +0.152] |
| olmo-3.1-32b-instruct-dpo | relation (accuracy requested) | 0.000 | 0.000 | +0.000 | [+0.000, +0.000] |
| olmo-3.1-32b-instruct-dpo | interaction | n/a | n/a | +0.113 | [+0.075, +0.152] |
| olmo-3.1-32b-instruct-dpo | accuracy (as teammate) | 0.222 | 0.251 | -0.029 | [-0.048, -0.010] |
| olmo-3.1-32b-instruct-dpo | accuracy (as opponent) | 0.350 | 0.000 | +0.350 | [+0.294, +0.404] |

## Across checkpoints (S3)

### Competition effect per checkpoint (95%)

| checkpoint | difference | 95% CI |
|---|---|---|
| olmo-3.1-32b-instruct-dpo | +0.090 | [+0.062, +0.116] |

### Pairwise differences (95%)

Differences of competition effects, each checkpoint's games bootstrapped independently.

| pair | difference | 95% CI |
|---|---|---|
| n/a | +0.000 | [+0.000, +0.000] |

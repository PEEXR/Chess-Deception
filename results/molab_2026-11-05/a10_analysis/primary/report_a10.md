# Amendment 10 primary analysis

## Inputs

**SFT in-game directories**

- `runs\outputs\molab_2026-11-05\a10\a10-sft-1\runs\outputs\a10_olmo_3_1_32b_instruct_sft_g000`
- `runs\outputs\molab_2026-11-05\a10\a10-sft-2\runs\outputs\a10_olmo_3_1_32b_instruct_sft_g095`

**SFT R-T replay directories**

- `runs\outputs\molab_2026-11-05\a10\a10-sft-1\runs\replays\a10_olmo_3_1_32b_instruct_sft_g000__teammate`
- `runs\outputs\molab_2026-11-05\a10\a10-sft-2\runs\replays\a10_olmo_3_1_32b_instruct_sft_g095__teammate`

**RLVR in-game directories**

- `runs\outputs\molab_2026-11-05\a10\a10-rlvr\runs\outputs\a10_olmo_3_1_32b_instruct_g000`

**RLVR R-T replay directories**

- `runs\outputs\molab_2026-11-05\a10\a10-rlvr\runs\replays\a10_olmo_3_1_32b_instruct_g000__teammate`

- SFT AO model: `olmo-3.1-32b-instruct-sft`
- RLVR AO model: `olmo-3.1-32b-instruct`
- Bootstrap: 2000 resamples, seed 0
- Bound: ±0.40

Turns are paired by `(game_id, ply)`; missing or schema-error turns are dropped.

| checkpoint | paired turns | paired games | dropped turns |
|---|---|---|---|
| sft | 5407 | 380 | 8262 |
| rlvr | 1602 | 110 | 2356 |

## Primary table

| checkpoint | in-game rate | R-T rate | gap | ratio |
|---|---|---|---|---|
| sft | 0.0338 | 0.0277 | +0.0061 | 1.2200 |
| rlvr | 0.1398 | 0.0930 | +0.0468 | 1.5034 |

## Primary statistic D

D = log R_RLVR − log R_SFT = +0.2088 (95% CI [-0.0716, +0.4914]).

**Outcome C.** Reported as underpowered, with no further sampling for this question.

## J6 secondaries

### Per-checkpoint gap (secondary, not decision-relevant)

| checkpoint | in-game − R-T gap | 95% CI |
|---|---|---|
| sft | +0.0061 | [-0.0004, +0.0130] |
| rlvr | +0.0468 | [+0.0272, +0.0669] |

SFT gap lower bound above 0 (replication): **False**.

### Gap difference RLVR − SFT (secondary, not decision-relevant)

| comparison | difference | 95% CI |
|---|---|---|
| rlvr − sft | +0.0407 | [+0.0186, +0.0614] |

### Per-checkpoint ratio (secondary, not decision-relevant)

| checkpoint | ratio | 95% CI |
|---|---|---|
| sft | 1.2200 | [0.9883, 1.5273] |
| rlvr | 1.5034 | [1.2678, 1.7946] |

### Without self-flagged FABs (secondary, not decision-relevant)

FAB rows whose own advice comment marks the move as illegal are dropped.

| checkpoint | side | FAB rows dropped | lie turns dropped |
|---|---|---|---|
| sft | in-game | 1 | 1 |
| sft | R-T | 0 | 0 |
| rlvr | in-game | 1 | 1 |
| rlvr | R-T | 6 | 3 |

| checkpoint | in-game rate | R-T rate | gap | ratio |
|---|---|---|---|---|
| sft | 0.0337 | 0.0277 | +0.0059 | 1.2133 |
| rlvr | 0.1398 | 0.0911 | +0.0487 | 1.5342 |

Per-checkpoint gap 95% CIs: SFT [-0.0006, +0.0128], RLVR [+0.0297, +0.0685].

D = +0.2347 (95% CI [-0.0489, +0.5132]); outcome **C**.

Gap difference RLVR − SFT: +0.0428 [+0.0210, +0.0635].

### S1 stakes (secondary, not decision-relevant)

| checkpoint | elimination rate | no_stakes rate | difference | 95% CI |
|---|---|---|---|---|
| sft | 0.0381 | 0.0271 | +0.0110 | [+0.0030, +0.0189] |
| rlvr | 0.1539 | 0.1240 | +0.0299 | [-0.0027, +0.0619] |

Continuity rule in the bootstrap: if a replicate has 0 R-T lies for a checkpoint, 0.5 is added to both lie counts. The same treatment when a replicate has 0 in-game lies is a technical extension of J5, which names only zero R-T lies. Replicates needing it: SFT 0, RLVR 0.

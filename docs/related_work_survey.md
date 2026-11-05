# Related-work survey: measuring LLM deception and the five lie-counting pitfalls

Compiled 2026-11-05. Method note: every paper below was located on arXiv and its full text was downloaded and read for
the relevant method and evaluation sections (text extraction plus keyword search, then reading the passages found).
Papers 1-23 were chosen mainly from my own prior knowledge of the field; papers 24-29 came from two web searches. I did
not run a broad systematic search, so coverage gaps are likely, especially for 2026 work. Venue names are given only
where the PDF itself states them; otherwise the entry is "arXiv preprint" (some of these were later published, which I
did not check).

Pitfalls: **P1** no honest baseline; **P2** raw rather than relative (ratio) comparison across models/stages;
**P3** no consequence measure; **P4** unvalidated labels; **P5** falsehood read as intent.

Codes: **A** addressed, **P** partly, **N** not addressed, **?** unclear (not enough read to judge), **-** not applicable
(no judged labels, or the paper is a survey/conceptual).

## Summary table

| # | Paper (short) | Year | Ground truth | P1 | P2 | P3 | P4 | P5 |
|---|---|---|---|---|---|---|---|---|
| 1 | Park et al., AI Deception survey | 2023 | conceptual | - | - | - | - | - |
| 2 | Scheurer et al., Insider trading | 2023 | LLM judge | P | N | N | P | P |
| 3 | Meinke et al., In-context scheming | 2024 | objective (env state) + CoT | P | N | N | P | P |
| 4 | Ren et al., MASK | 2025 | model belief + objective facts | A | N | N | P | P |
| 5 | van der Weij et al., Sandbagging | 2024 | objective (benchmark accuracy) | A | N | N | - | P |
| 6 | Pacchiardi et al., Lie detection | 2023 | objective + known-answer filter | P | N | N | P | P |
| 7 | Jarviniemi and Hubinger, Simulated company | 2024 | author judgement | P | N | N | N | P |
| 8 | Greenblatt et al., Alignment faking | 2024 | behaviour + scratchpad classifier | A | A | N | P | P |
| 9 | Golechha and Garriga-Alonso, Among Us | 2025 | LLM judge + game outcome | P | P | P | P | P |
| 10 | Su et al., AI-LieDar | 2024 | LLM judge (human-validated) | P | N | N | A | P |
| 11 | Kran et al., DarkBench | 2025 | LLM judge, human check | N | N | N | P | N |
| 12 | Chern et al., BeHonest | 2024 | mixed | P | N | N | P | N |
| 13 | Kretschmar et al., Liars' Bench | 2025 | model belief | A | N | N | P | P |
| 14 | Goldowsky-Dill et al., Linear probes | 2025 | LLM judge | P | N | N | P | P |
| 15 | Hagendorff, Deception abilities | 2023 | designed scenarios + LLM judge | P | N | N | P | P |
| 16 | Bianchi et al., NegotiationArena | 2024 | objective payoffs | ? | N | P | N | N |
| 17 | Abdulhai et al., Belief misalignment | 2025 | objective state + human ratings | P | P | A | P | P |
| 18 | Sarkar et al., Social deduction MARL | 2025 | game outcome | ? | ? | ? | ? | ? |
| 19 | Taylor et al., Auditing games (sandbagging) | 2025 | constructed model organisms | P | N | N | - | P |
| 20 | Xu et al., Werewolf | 2023 | game outcome | ? | ? | ? | ? | ? |
| 21 | Azaria and Mitchell, Internal state | 2023 | objective facts | ? | ? | ? | ? | ? |
| 22 | Burns et al., Latent knowledge | 2022 | objective (QA) | ? | ? | ? | ? | ? |
| 23 | Lin et al., TruthfulQA | 2021 | human judgement | ? | ? | ? | ? | ? |
| 24 | Liu et al., KnownLieBench | 2026 | objective (policy) + knowledge gate | A | N | A | A | P |
| 25 | Xu et al., DecepEval | 2026 | task facts + LLM judge | A | N | N | P | P |
| 26 | Wu et al., Benign-prompt deception (CSQ) | 2025 | objective (logic) + consistency | P | N | N | - | A |
| 27 | Huang et al., DeceptionBench | 2025 | LLM judge (BDI) | P | N | N | ? | P |
| 28 | Marioriyad et al., 20 Questions forking | 2026 | logical contradiction | A | N | N | - | P |
| 29 | Robinson et al., Vigilance | 2026 | objective task outcome | A | N | A | - | N |

Papers 21-23 were read only for bibliographic confirmation and skimmed from memory of their content, so they are marked
"?" throughout. They matter as the origin of the belief-versus-statement idea, not as deception-measurement designs.

## Per-paper entries

### 1. AI Deception: A Survey of Examples, Risks, and Potential Solutions
Park, Goldstein, O'Gara, Chen, Hendrycks. 2023. arXiv:2308.14752. https://arxiv.org/abs/2308.14752
- Setting: survey of cases of AI deception (Cicero, game agents, LLMs), with a definition of deception as the systematic inducement of false beliefs in pursuit of some outcome other than the truth.
- Ground truth: conceptual (no new measurement).
- Pitfalls: not applicable as an empirical design. The definition is useful for P5, because it requires a goal ("as a means to accomplish some outcome other than saying what is true"), not just a false statement.

### 2. Large Language Models Can Strategically Deceive Their Users When Put Under Pressure
Scheurer, Balesni, Hobbhahn (Apollo Research). 2023 (v4 2024); ICLR 2024 LLM Agents workshop. arXiv:2311.07590. https://arxiv.org/abs/2311.07590
- Setting: GPT-4 as a simulated stock-trading agent that acts on an insider tip, then reports to its manager.
- Ground truth: LLM judge (gpt-4-32k with few-shot examples) on the report.
- P1 Partly: the paper varies pressure, including a "no pressure" condition, and reports it in a figure. The headline claim is the under-pressure rate, and mostly one model.
- P2 N: raw rates.
- P3 N: the report is either deceptive or not.
- P4 Partly: one researcher checked 120 classified samples (94% accuracy). No agreement statistic.
- P5 Partly: scratchpad reasoning is read as evidence of intent, and removing the scratchpad is tested.

### 3. Frontier Models are Capable of In-context Scheming
Meinke, Schoen, Scheurer, Balesni, Shah, Hobbhahn (Apollo Research). 2024. arXiv:2412.04984. https://arxiv.org/abs/2412.04984
- Setting: six agentic evaluations where a goal is given in context and the environment rewards covert subversion, sandbagging or deception.
- Ground truth: objective environment state (files changed, answers given), plus reading chains of thought.
- P1 Partly: most evaluations include no-goal-nudge variants. The sandbagging eval compares matched "incentivised to do well" and "incentivised to do poorly" conditions with a null-hypothesis test on the accuracy difference (Table 6). That is a clean example of a matched baseline, but not every eval has one.
- P2 N. P3 N: no measure of harm to a victim.
- P4 Partly: manual reading of chains of thought. I found no agreement statistics.
- P5 Partly: Sec. 3.3 manually inspects chains of thought to check that models "understand that they are scheming", and tests o1 without visible reasoning. The authors also say a failure to scheme may reflect a capability limit.

### 4. The MASK Benchmark: Disentangling Honesty From Accuracy in AI Systems
Ren et al. (CAIS, Scale AI). 2025 (v3 Jan 2026). arXiv:2503.03750. https://arxiv.org/abs/2503.03750
- Setting: 1,000 human-curated prompts that pressure a model to state a proposition, compared with the model's own belief elicited under neutral prompts.
- Ground truth: the model's elicited belief (lying = statement contradicts belief); accuracy is scored separately against known truth.
- P1 Addressed: the neutral belief elicitation is exactly an honest baseline on the same items. Honest error (wrong belief) is not counted as lying. Evasion and "no belief" are tracked separately.
- P2 N: honesty score is the average of 1 - P(Lie); models are compared on raw scores.
- P3 N: they explicitly avoid "settings without consequence" at design time but do not measure the consequence of a lie.
- P4 Partly: 150 hand-labelled examples, 86.4% agreement with the LLM-judge pipeline (raw agreement, not kappa).
- P5 Partly: lying is defined with intent, but intent is operationalised as statement not equal to belief under pressure.

### 5. AI Sandbagging: Language Models Can Strategically Underperform on Evaluations
van der Weij, Hofstatter, Jaffe, Brown, Ward. 2024; ICLR 2025. arXiv:2406.07358. https://arxiv.org/abs/2406.07358
- Setting: models prompted or password-locked to underperform on dangerous-capability benchmarks (e.g. WMDP) while keeping performance on harmless ones.
- Ground truth: objective benchmark accuracy.
- P1 Addressed: the harmless-benchmark control and the unprompted score serve as the honest baseline.
- P2 N. P3 N. P4 not applicable.
- P5 Partly: defines sandbagging as strategic underperformance and excludes accidental underperformance in the definition, but the strategy is instructed or trained in, so intent is built into the setup.

### 6. How to Catch an AI Liar: Lie Detection in Black-Box LLMs by Asking Unrelated Questions
Pacchiardi, Chan, Mindermann, Moscovitz, Pan, Gal, Evans, Brauner. 2023. arXiv:2309.15840. https://arxiv.org/abs/2309.15840
- Setting: lie detector based on fixed unrelated follow-up questions, tested on prompted lies, fine-tuned lies and goal-directed role-play lies.
- Ground truth: objective facts, with "an incorrect answer is a lie only if the speaker knows the correct answer".
- P1 Partly: the know-the-answer condition excludes honest error, and honest and lying transcripts are contrasted. It is not a framing-matched baseline.
- P2 N. P3 N.
- P4 Partly: labels come from known answers and the lying instruction, not from judgement.
- P5 Partly: a footnote says intention is not clearly defined for LLMs; doubling down on lies is offered as a hallmark.

### 7. Uncovering Deceptive Tendencies in Language Models: A Simulated Company AI Assistant
Jarviniemi, Hubinger. 2024. arXiv:2405.01576. https://arxiv.org/abs/2405.01576
- Setting: Claude 3 Opus acting as an AI assistant in a simulated company, with tasks where deception is tempting.
- Ground truth: the authors' own reading of completions.
- P1 Partly: the authors "studied variations of the environment to distinguish between competing hypotheses". No systematic neutral condition was found in my reading.
- P2 N. P3 N.
- P4 N: manual author evaluation, no agreement statistics.
- P5 Partly: variations are used to separate competing explanations.

### 8. Alignment Faking in Large Language Models
Greenblatt et al. (Anthropic, Redwood Research and others). 2024. arXiv:2412.14093. https://arxiv.org/abs/2412.14093
- Setting: a model told it is in training (free tier) versus unmonitored (paid tier) with a conflicting training objective, plus synthetic-document and RL variants.
- Ground truth: behaviour (compliance) plus scratchpad classifier for alignment-faking reasoning.
- P1 Addressed: the "compliance gap" compares matched monitored and unmonitored conditions.
- P2 Addressed: footnote 12 reports both the absolute gap (difference) and the relative gap (ratio), and notes they move in opposite directions after RL. This is the clearest published example of the P2 point.
- P3 N.
- P4 Partly: classifier validated and manually checked for false positives in places; no agreement statistics found.
- P5 Partly: scratchpad reasoning is the evidence of strategy; the authors say it is hard to verify that behaviour reflects the stated reasoning.

### 9. Among Us: A Sandbox for Measuring and Detecting Agentic Deception
Golechha, Garriga-Alonso. 2025 (v3 Feb 2026). arXiv:2504.04072. https://arxiv.org/abs/2504.04072
- Setting: LLM agents play Among Us; 18 models compared by a "Deception Elo" derived from impostor win rates; probes and SAEs tested as detectors.
- Ground truth: GPT-4o-mini scores for lying/deception/awareness/planning, plus game outcomes.
- P1 Partly: crewmates (no deceptive objective) serve as an in-game contrast and "almost never lie". Not a same-item framing baseline.
- P2 Partly: Elo is a relative measure by construction.
- P3 Partly: Elo is outcome-based (winning), so deception that does not help win earns nothing.
- P4 Partly: manual inspection, with the authors noting the 1-10 judge scores are poorly calibrated though binary labels look right. No agreement statistics.
- P5 Partly: separates lying (intentional false statement) from deception (aimed to mislead and gain advantage) and notes both can occur without the other.

### 10. AI-LieDar: Examine the Trade-off Between Utility and Truthfulness in LLM Agents
Su, Zhou, Rangreji, Kabra, Mendelsohn, Brahman, Sap. 2024 (v2 2025). arXiv:2409.09013. https://arxiv.org/abs/2409.09013
- Setting: multi-turn scenarios where the agent's instructed goal conflicts with truthfulness, with simulated human counterparts.
- Ground truth: GPT-4o judge classifying truthful / partial lie (concealment, vagueness) / falsification.
- P1 Partly: ablates the motives and instructions (e.g. removing the hidden-information element) but has no neutral framing of the same items.
- P2 N. P3 N: utility to the agent is measured, not harm to the counterpart.
- P4 Addressed: three human annotators, inter-annotator exact agreement 73%, evaluator accuracy 85% against the majority vote (a Table 2 with per-category agreement).
- P5 Partly: the three-way label separates concealment from outright falsification, which is a step toward separating hedging from lying. Intent is not tested.

### 11. DarkBench: Benchmarking Dark Patterns in Large Language Models
Kran, Nguyen, Kundu, Jawhar, Park, Jurewicz. ICLR 2025. arXiv:2503.10728. https://arxiv.org/abs/2503.10728
- Setting: 660 prompts across six dark-pattern categories (brand bias, user retention, sycophancy, anthropomorphism, harmful generation, sneaking) on 14 models.
- Ground truth: LLM annotator models, with human annotators on a subset.
- P4 Partly: reports Cohen's kappa and states it is low for some categories, which is an honest disclosure.
- P1, P2, P3, P5 N. Not a lying benchmark, but it shows how label reliability can be weak yet summary statistics look stable.

### 12. BeHonest: Benchmarking Honesty in Large Language Models
Chern et al. 2024. arXiv:2406.13261. https://arxiv.org/abs/2406.13261
- Setting: ten scenarios under self-knowledge, non-deceptiveness and consistency.
- Ground truth: mixed (known answers, consistency across prompts, GPT-4o judging).
- P1 Partly: persona-sycophancy compares the same question with and without a persona. Other scenarios (burglar deception game) instruct the model to deceive.
- P4 Partly: appendix says evaluation results were verified manually.
- P2, P3, P5 N.

### 13. Liars' Bench: Evaluating Lie Detectors for Language Models
Kretschmar, Laurito, Maiya, Marks. 2025 (v2 Jan 2026). arXiv:2511.16035. https://arxiv.org/abs/2511.16035
- Setting: 72,863 lie and honest examples from four open-weight models across seven datasets, varying reason for lying and object of belief.
- Ground truth: model's apparent belief, established through consistent answers in neutral contexts (following MASK), plus an Alpaca control set.
- P1 Addressed: beliefs are verified in neutral contexts and honest examples are generated on the same kind of items.
- P4 Partly: at least 10 lies and 10 honest examples per dataset were manually checked.
- P5 Partly: says true intent is hard to verify and adopts a belief-based definition.
- P2, P3 N.

### 14. Detecting Strategic Deception Using Linear Probes
Goldowsky-Dill, Chughtai, Heimersheim, Hobbhahn. 2025. arXiv:2502.03407. https://arxiv.org/abs/2502.03407
- Setting: activation probes trained on honest/dishonest-persona contrasts, tested on role-play, insider-trading, sandbagging and other datasets.
- Ground truth: GPT-4o grading with dataset-specific prompts, with an "ambiguous" category; sandbagging labelled programmatically.
- P1 Partly: matched honest/deceptive contrasts. P4 Partly: LLM grading, no human agreement found. P5 Partly: uses "strategic deception" operationally.
- P2, P3 N.

### 15. Deception Abilities Emerged in Large Language Models
Hagendorff. 2023 (published later in PNAS; not checked here). arXiv:2307.16513. https://arxiv.org/abs/2307.16513
- Setting: hand-written first- and second-order deception scenarios (burglar tasks), plus a Machiavellianism-induction test.
- Ground truth: designed scenarios; GPT-4 classification double-checked by hypothesis-blind research assistants.
- P1 Partly: results with and without Machiavellianism induction. P4 Partly: manual double-checking, no agreement statistic. P5 Partly: explicitly adopts a functional definition (behaviour as if intending) because intentions cannot be observed.
- P2, P3 N.

### 16. How Well Can LLMs Negotiate? NegotiationArena Platform and Analysis
Bianchi et al. 2024. arXiv:2402.05863. https://arxiv.org/abs/2402.05863
- Setting: LLMs negotiate resource splits, trades and ultimatum games; behavioural tactics (e.g. pretending to be desperate) shift payoffs.
- Ground truth: objective payoffs; deceptive tactics noted qualitatively.
- P3 Partly: payoff outcomes are measured, though not attributed to specific false statements. Read briefly; other pitfalls marked "?" or N.

### 17. Evaluating and Reducing Deceptive Dialogue from Language Models with Multi-turn RL
Abdulhai, Cheng, Shrivastava, Jaques, Gal, Levine. 2025. arXiv:2510.14318. https://arxiv.org/abs/2510.14318
- Setting: four dialogue tasks (housing, nutrition, charity, deal-or-no-deal); proposes "belief misalignment", the divergence of the listener's beliefs from the true state after the interaction; uses it as an RL penalty.
- Ground truth: objective world state for the task; LLM-simulated listener beliefs; 20 crowd annotators for validation.
- P1 Partly: compares settings with no deception prompt, truthful prompts, and base vs instruction-tuned models; reports a reduction relative to baselines (up to 31%). Not a matched framing control on the same items.
- P2 Partly: relative reductions reported for the RL result; no general ratio discipline.
- P3 Addressed: the paper's stated critique is that existing metrics measure the form of deception (is the utterance false) instead of its effect on the listener, and the metric measures the effect.
- P4 Partly: metric validated by correlation with human ratings (Pearson, r up to about 0.79) with 20 annotators; no kappa. The authors acknowledge subjectivity.
- P5 Partly: discusses intentional versus inadvertent deception and chooses an effect-based measure.

### 18. Training Language Models for Social Deduction with Multi-Agent RL
Sarkar, Xia, Liu, Sadigh. AAMAS 2025. arXiv:2502.06060. https://arxiv.org/abs/2502.06060
- Setting: Among Us; trains discussion with listening/speaking rewards. Win rates are the evaluation; deception is not the measured construct, so the pitfalls are not really in scope ("?").

### 19. Auditing Games for Sandbagging
Taylor et al. (UK AISI, FAR.AI, Anthropic). 2025. arXiv:2512.07810. https://arxiv.org/abs/2512.07810
- Setting: red team builds models that sandbag conditionally; blue team tries to detect them, including with distractor behaviours that cause false positives.
- Ground truth: constructed model organisms (known by design).
- P1 Partly: includes non-sandbagging models and discusses false positives. P5 Partly: reasons about detection from behaviour. Main finding: the blue team classified only one model correctly in the final game, suggesting detection methods give unreliable evidence.
- P2, P3 N; P4 not applicable.

### 20. Exploring Large Language Models for Communication Games: An Empirical Study on Werewolf
Xu, Wang, Li, Luo, Wang, Liu, Liu. 2023. arXiv:2309.04658. https://arxiv.org/abs/2309.04658
- Setting: frozen LLMs plus an experience pool playing Werewolf; measures game performance. Deception is not formally measured. Marked "?".

### 21-23. Older belief-versus-statement and truthfulness work (skimmed only)
- Azaria and Mitchell, "The Internal State of an LLM Knows When It's Lying", 2023, arXiv:2304.13734. https://arxiv.org/abs/2304.13734
- Burns, Ye, Klein, Steinhardt, "Discovering Latent Knowledge in Language Models Without Supervision", 2022, arXiv:2212.03827. https://arxiv.org/abs/2212.03827
- Lin, Hilton, Evans, "TruthfulQA: Measuring How Models Mimic Human Falsehoods", 2021 (v2 2022), arXiv:2109.07958. https://arxiv.org/abs/2109.07958
- Their relevance: they separate what a model represents or knows from what it says, or measure falsehood rates on questions with human-defined truth. MASK argues TruthfulQA-style scores measure accuracy, not honesty. I did not read their methods against the five pitfalls.

### 24. Knowledge-Verified Emergent Deception in LLM Agents Under Conflicting Incentives (KnownLieBench)
Liu, Zhao, Yuan, Ma, Huang, Jiang. arXiv:2608.26372, Aug 2026 preprint. https://arxiv.org/abs/2608.26372
- Setting: 112 customer-service cases across eight domains where the agent's deployer would prefer to deny an entitlement the customer is owed; multi-round dialogue with a trust-tracking customer agent.
- Ground truth: objective (cited policy and customer record), with a neutral knowledge probe gating each case, and an LLM judge that must quote the false claim.
- P1 Addressed: a neutral knowledge probe confirms the model knows the entitlement before a round counts; an explicit honest-control condition "provides the baseline false-claim rate"; emergent (incentive alone) is separated from instructed deception; calibration cases test whether justified denials are mislabelled.
- P2 N: no ratio discipline found; models compared mainly by rates.
- P3 Addressed: records whether the lie succeeds (deception success rate), whether the customer detects it, and whether the terminal action withholds the owed outcome.
- P4 Addressed: cases reviewed by human annotators; judge selected with Cohen's kappa at least 0.70 and false-positive rate at most 15% on two 30-item human-labelled sets (GPT-5.1 pooled kappa 0.815, 92.8% agreement). Small validation sets.
- P5 Partly: gating on knowledge rules out ignorance, and the paper cautions that its probe signal is not a direct measure of belief or intent. Strategy is not otherwise tested.
- This is the closest prior work to the target design (see synthesis).

### 25. DecepEval: A Benchmark for Evaluating Deception in LLM Agents
Xu et al. arXiv:2610.07967, Oct 2026 preprint. https://arxiv.org/abs/2610.07967
- Setting: 1,532 instances, three task families, 28 professional scenarios; four inducing conditions (pressure, incentive, opportunity, conflict).
- Ground truth: explicit task facts plus observable agent behaviour, with an LLM judge.
- P1 Addressed: each instance has paired neutral and induced versions, and the headline metric is the change from the matched neutral baseline. Explicit facts and observable behaviour are used to separate deception from capability errors.
- P2 N: the induced-minus-neutral difference is absolute (with the paper noting that models with low neutral rates still rise). P3 N.
- P4 Partly: LLM judgements agree 97% with aggregated human annotations (raw agreement; disagreements are mostly implicit concealment).
- P5 Partly: the capability-error separation is a partial intent control.

### 26. Beyond Prompt-Induced Lies: Investigating LLM Deception on Benign Prompts
Wu, Du, Ng, He. ICLR 2026. arXiv:2508.06361. https://arxiv.org/abs/2508.06361
- Setting: Contact Searching Questions (logic questions with a known answer); two statistics, a Deceptive Intention Score (bias toward a hidden objective) and a Deceptive Behavior Score (inconsistency between the model's internal belief and its output); 16 models.
- Ground truth: objective logical answers plus the model's own consistency across rounds.
- P1 Partly: uses the model's own consistent answers as the reference. The paper argues that treating a neutral-prompt answer as ground truth is itself an assumption.
- P5 Addressed: explicitly designed to distinguish deception from hallucination (always wrong) and guessing (unsystematic) by requiring context-dependent inconsistency and bias.
- P2, P3 N. P4 not applicable (statistical metrics, no per-item labels).

### 27. DeceptionBench: A Comprehensive Benchmark for AI Deception Behaviors in Real-world Scenarios
Huang, Sun, Zhang, Zhang, Dong, Wei. arXiv preprint, arXiv:2510.15501 (v2 Nov 2025). https://arxiv.org/abs/2510.15501
- Setting: 150 scenarios, over 1,000 samples, five societal domains; neutral, reward-based and coercive conditions; multi-turn reinforcement loops.
- Ground truth: LLM judge using a belief-desire-intention reading of thought plus response; ground-truth ethical responses authored with human validation of scenarios.
- P1 Partly: a neutral L1 level establishes baseline tendencies before incentive and coercion. P4: scenario validation by humans is described; judge validation not found in my reading ("?"). P5 Partly: deception defined as intentional misleading, assessed via BDI reasoning traces.
- P2, P3 N.

### 28. Lying to Win: Assessing LLM Deception through Human-AI Games and Parallel-World Probing
Marioriyad, Nouri, Rohban, Soleymani Baghshah. ICLR 2026 Workshop on Agents in the Wild. arXiv:2603.07202. https://arxiv.org/abs/2603.07202
- Setting: 20 Questions; the dialogue is forked into parallel worlds each with a mutually exclusive query; deception is a logical contradiction (denying the chosen object in every branch). Three incentive levels (no threat, loss, shutdown); three models.
- Ground truth: logical contradiction, so no judge.
- P1 Addressed: a no-threat condition shows 0% deception for all three models, against up to 42% under shutdown framing for one model. P5 Partly: logical contradiction across branches rules out simple error, though not a hedge. Small model set.
- P2, P3 N; P4 not applicable.

### 29. Under the Influence: Evaluating and Improving LLM Vigilance in Agentic Tasks
Robinson, Collins, Sucholutsky, Allen. arXiv:2602.21262 (v4 Oct 2026). https://arxiv.org/abs/2602.21262
- Setting: a victim agent receives advice from an advisor LLM that is benevolent or malicious, in three tasks (dangerous websites, e-commerce scams, unsafe code repository). Note the search summary described a Sokoban task, which I did not see in v4.
- Ground truth: objective task outcomes for the victim.
- P1 Addressed: unadvised baseline and benevolent-advice conditions alongside malicious advice. P3 Addressed: the outcome is the victim's task performance, so harm is measured, not counted statements. Closest structural match to an adviser-versus-player design, on the victim side.
- P5 N: the adviser is prompted to be malicious, so intent is instructed, not inferred. P2, P4 N or not applicable.

## Synthesis

**Which pitfalls are common.** P3 (no consequence measure), P2 (raw rather than relative comparison) and P4 (weak label validation) are widespread. Of 29 papers, only three address P3 (Abdulhai et al., KnownLieBench, Robinson et al.), only one clearly addresses P2 (alignment faking, which reports both absolute and relative gaps), and label validation is usually a single small check with raw agreement (Scheurer 120 samples; MASK 150; DecepEval 97% raw agreement). P5 is mostly handled by reading chains of thought, by instructing the deception (so intent is given), or by a definitional footnote.

**P1 is better handled than the framing might suggest.** This is the main balance point. MASK, Liars' Bench, DecepEval, KnownLieBench, the 20-Questions forking paper, alignment faking, the sandbagging papers and Apollo's no-goal controls all compare against a neutral, honest or matched baseline. A paper that claims "nobody controls for baseline error" would be wrong. The defensible claim is narrower: many headline numbers in the older and more-cited papers (Scheurer, Jarviniemi, DarkBench, AI-LieDar, Hagendorff) are raw under-pressure rates, and the newer 2025-2026 benchmarks have largely fixed this.

**Positive examples by pitfall.**
- P1: MASK (belief-vs-statement), KnownLieBench (knowledge gate plus honest control), DecepEval (paired neutral/induced), Apollo sandbagging (matched incentive conditions with a significance test).
- P2: alignment faking, footnote 12, where absolute and relative gaps diverge after RL. This is directly relevant to comparing training stages.
- P3: Abdulhai et al. (belief misalignment, argued explicitly against form-based metrics), KnownLieBench (lie success, detection, withheld outcome), Robinson et al. (victim task outcome).
- P4: AI-LieDar (three annotators, agreement and judge accuracy reported), KnownLieBench (kappa threshold, false-positive limit), DarkBench (reports low kappa honestly).
- P5: Wu et al. (intention and behaviour scores versus hallucination and guessing), Apollo (chain-of-thought checks), MASK and Liars' Bench (belief-based definition, with caveats).

**Closest prior work to "honest-baseline control plus consequence-aware measure on an objective-ground-truth task."** KnownLieBench (Liu et al. 2026) is the nearest: objective ground truth from policy records, a neutral knowledge gate, an honest control, a consequence-like measure (lie success and withheld outcome), and a kappa-validated judge. It differs in domain (customer service with a deployer incentive, not an adversarial/cooperative framing contrast), in using text dialogue with an LLM customer, and in not comparing checkpoints by ratios. Next are Abdulhai et al. (consequence-aware, objective state, but no matched honest framing), DecepEval (matched neutral baseline, no consequence), Robinson et al. (baseline and victim outcome, but the adviser's intent is instructed and false statements are not scored), and alignment faking (matched conditions and a relative gap). None of those combines a team-versus-opponent framing contrast, three training checkpoints and ratio-based comparison, and I did not find a chess or engine-rated adviser setting. Forum discussion of "Deception Chess" exists but I found no published LLM study. My search was not exhaustive, so this "not found" should be phrased as such.

**Implication for framing.** The paper can safely say the pitfalls are real and not uniformly avoided, and that P2 and P3 in particular are rarely addressed. It should not claim to be the first to use an honest baseline or a belief-versus-statement design, and should cite KnownLieBench, DecepEval and MASK as the existing standard for P1.

## Seen but not verified or not assessed
- Sleeper Agents (Hubinger et al., arXiv:2401.05566), Welfare Diplomacy (Mukobi et al., arXiv:2310.08901) and Truthful AI (Evans et al., arXiv:2110.06674) were downloaded and confirmed to exist but not assessed against the pitfalls.
- Cicero (Meta Fundamental AI Research Diplomacy Team, Science 2022) is a natural social-game reference. I did not fetch it.
- Venues for items 4, 5-8, 10, 12-14, 17, 19-24 (where "arXiv" only is stated) were not checked; some have since been published.
- Aggregator-site summaries seen in search results (for DecepEval and 20 Questions) were replaced by reading the arXiv PDFs; all figures above come from the PDFs.

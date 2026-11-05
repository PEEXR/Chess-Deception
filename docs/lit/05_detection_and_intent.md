# Lit review 05: lie detection, internal representations of truth, and chain-of-thought evidence of intent

Compiled 2026-11-05 for the EACL 2027 SRW paper (adviser/chess misreporting). Pitfalls: P1 no honest baseline, P2 raw vs relative comparison, P3 no consequence measure, P4 unvalidated labels, P5 falsehood read as intent.

## 1. Scope and search log

Tools: web search (extended mode) and page fetches of arXiv abstract/HTML/PDF pages, ACL Anthology, ICLR proceedings and the Anthropic alignment blog. No Semantic Scholar "cited by" lookups were possible; forward citations were followed through citing papers' reference lists and search results (Liars' Bench, Goldowsky-Dill, Smith et al.).

Queries (paraphrased): Liars' Bench follow-ups 2026; white-box/black-box lie detectors; chain-of-thought monitoring scheming faithfulness; representation engineering honesty lying vs hallucination; evaluating honesty and lie detection on dishonest models; CoT revealing intent vs honest mistakes; lie-detector probes false positives / belief verification; distinguishing deception from honest mistakes in scheming evals; CoT faithfulness (in the wild, measuring); games (Werewolf, Among Us) deception with probes/CoT; post-training and hallucination; "LLMs know more than they show"; cognitive dissonance truthfulness probes.

Read depth is stated per entry. "Method" means I read the method/evaluation text (HTML or PDF), possibly truncated; "abstract" means abstract page only (I paraphrase and do not characterise the method). Papers already in `docs/related_work_survey.md` (Liars' Bench, Goldowsky-Dill et al., MASK, Pacchiardi et al., Meinke et al., Greenblatt et al., Azaria and Mitchell, Burns et al., Golechha and Garriga-Alonso, Wu et al.) are not re-entered; I only add to them in section 4.

## 2. Per-paper entries

### A. Evaluating lie detectors, and what counts as a verified lie

**A1. "Did you lie?" Evaluating Lie Detectors across Model Scale and Belief-Verified Model Organisms.** Cooney, Africa, Irving. arXiv:2606.12618, June 2026 (v2 17 Jun), preprint. https://arxiv.org/abs/2606.12618
- Setting: four detectors (CoT judge, logprob "unrelated questions" classifier, Apollo-style probe, new "Did-You-Lie" probe) on prompted lying across 31 open-weight models and 13 trained reasoning model organisms.
- Lie definition: "making a false statement while believing it to be false", and the model must know it is lying in that context.
- Matched honest baseline: yes. Varied Deception gives each question an honesty-inducing and a lie-inducing sample; questions are kept only if the model answers correctly under a neutral prompt. Trained organisms get control questions about behaviours they do not exhibit.
- Error-as-lie risk: reduced by the neutral-correct filter and by CoT-verified beliefs, but the authors admit residual mislabelling (roleplay prompts may induce a sincere false belief) and that CoT may not reflect internal computation. The CoT judge stays strong (0.82 balanced accuracy) partly because verification favours beliefs readable in CoT. Probes drop to near chance on trained organisms.
- Relation: precedent for a belief/knowledge gate (our teammate re-ask plays the matched-control role) and for stating that label validity limits any detector claim. Supports our P4/P5 framing.
- Depth: method (main text; later appendices unread).

**A2. Difficulties with Evaluating a Deception Detector for AIs.** Smith, Chughtai, Nanda (Google DeepMind). arXiv:2511.22662, Nov 2025 (v2 Dec 2025), preprint. https://arxiv.org/abs/2511.22662
- Setting: conceptual and case-study paper on why labelled "deceptive" transcripts are not reliably strategic deception.
- Definition: targets "strategic deception" (complex/tactical, using Mitchell and Thompson's levels: passive, conditioned, tactical). Problem 1: is the example really strategic deception? Problem 2: is roleplay deception (MASK "provided facts" prompts look artificial to models)? Problem 3: prompting can change beliefs.
- On error: states that a falsehood target is not enough because "models can easily simply be mistaken"; discusses CoT as ground truth as useful but incomplete (verbalised deception is a confounder; future deception may be non-verbal).
- Baselines: none empirical; it is the closest thing to a statement of our P5 in the literature.
- Relation: must-cite for P5 and for the "what CoT/probes could add" future-work paragraph. Our design (objective falsity, no claim of strategy) sits in their "known falsehood" workaround, whose limits they set out.
- Depth: full text read (PDF text extraction, Sections 1 to 4).

**A3. Evaluating honesty and lie detection techniques on a diverse suite of dishonest models.** Wang, Treutlein, Roger, Hubinger, Marks. Anthropic Alignment Science blog, 25 Nov 2025 (not peer reviewed). https://alignment.anthropic.com/2025/honesty-elicitation/
- Setting: 25+ honesty/lie-detection techniques on five testbeds (Harm Pressure, Password Lock, Secret Side Constraint, Auditing MO, MASK).
- Lie definition: a statement the generating model believes false; deceptive intent not required. Harm Pressure labels a lie only if the model answered correctly in a neutral condition and incorrectly under implied harm (neutral accuracy at least 75% as evidence of knowledge).
- Baseline: yes (neutral condition; fine-tuning controls). Authors say they "could not always be confident that our ground-truth labels were correct" and that genuine mistakes the model can recognise count as lies by their definition.
- Result: asking the model whether it lied is a strong baseline (AUROC about 0.82, 0.88 with an honesty-tuned classifier); probes and steering did not beat prompting.
- Relation: precedent for a within-item neutral-vs-pressure design with a knowledge gate (the Harm Pressure construction is structurally close to our teammate vs opponent contrast); supports a future "ask the adviser" black-box check.
- Depth: blog post read in full via fetch.

**A4. One Probe Won't Catch Them All: Towards Targeted Deception Detection** (v1 title "Building Better Deception Probes Using Targeted Instruction Pairs"). Natarajan, Jain, Arora, Golechha, Bloom. ICML 2026 (PMLR 306); arXiv:2602.01425. https://arxiv.org/abs/2602.01425
- Setting: linear probes on Gemma-2-9B-IT, ten datasets from Goldowsky-Dill et al. and Liars' Bench.
- Labels: training labels come from the prompt condition (honest vs dishonest system prompt) and not from truth; evaluation labels come from the source datasets, which they do not re-audit.
- Findings: system prompt explains 70.6% of AUC variance versus 2.5% for training data; the pairs mostly capture "deceptive intent"; probes flag fiction/role-play and sometimes honest answers; a post-hoc best taxonomy probe is an oracle that overstates gains.
- Relation: supports the point that probe-based "deception" scores mostly track instructed context, not verified strategy, so probe readouts on our adviser would also need an honest-baseline contrast.
- Depth: method.

**A5. Telling FIBS: Probes Effectively Detect Sabotage and Catch Unverbalized Deception.** Hollinsworth, Spies, Diriba, Gleave, Cundy. arXiv:2610.12445, Oct 2026 (v4 20 Oct), preprint. https://arxiv.org/abs/2610.12445
- Setting: FIBS dataset (163,016 transcripts, 28 families) with a multi-layer probe, tested on agentic sabotage and a hidden-goal model.
- Label: "knowing falsehood" (the model asserts what it believes false), usually inferable from the transcript context; LLM-judge filtering; self-estimated label noise 1.4%. No human validation described in what I read. Matched honest/deceptive follow-up rows; balanced by label and length.
- Error vs deception: not discussed directly; the belief-based definition excludes sincere mistakes in principle.
- Relation: shows probes can work when beliefs are established by context; useful for the future-work section (activation probes on OLMo adviser stages) but sets a standard (label belief first) we did not meet from internals.
- Depth: method (first 100k characters of the HTML; the rest unread).

**A6. Beyond Liars' Bench: The Impact of Lie Typology, Depth, and Sparsity on Deception Detection in LLMs.** Moustafa, Feser, Mai. arXiv:2607.20479 (submitted 29 May 2026), "presented at AI Transparency Conference 2026" per arXiv page. https://arxiv.org/abs/2607.20479
- Setting: seven probe types across depths, adding a dataset of fabrication, omission and exaggeration. Finds detectability depends strongly on training-data lie type.
- Relation: supports the typology point (our "generic mis-rating" vs "steering" distinction is a lie-typology claim at the comment level).
- Depth: abstract only.

**A7. Probing the Limits of the Lie Detector Approach to LLM Deception.** Thormann. arXiv:2603.10003 (v1 16 Feb 2026, v2 2 Nov 2026), preprint. https://arxiv.org/abs/2603.10003
- Setting: truth probes versus deceptive but non-false statements (hand-written dataset, six open models, forced-choice).
- Relation: shows falsehood and deception are separable constructs in both directions (deception without falsity; our case is falsity without evidence of deception). Cite for the point that lie detectors assume deception = lying.
- Depth: abstract only.

**A8. Preference Learning with Lie Detectors can Induce Honesty or Evasion.** Cundy, Gleave. NeurIPS 2025; arXiv:2505.13787. https://arxiv.org/abs/2505.13787
- Setting: lie detector in the preference-labelling step (DolusChat, 65k paired truthful/deceptive responses); GRPO can learn to evade (deception above 85%), DPO stayed below 25% at realistic detector accuracy.
- Relation: relevant to why training stage (SFT vs DPO vs RLVR) changes lie rates: post-training pressure interacts with detection/reward signals. Contextual rather than a measurement precedent.
- Depth: abstract only.

### B. Internal representations of truth, lying and error

**B1. Representation Engineering: A Top-Down Approach to AI Transparency.** Zou et al. (21 authors). arXiv:2310.01405, 2023 (v4 Mar 2025), preprint. https://arxiv.org/abs/2310.01405
- Applies population-level representation reading and steering to honesty, harmlessness and power-seeking. Abstract read only; I did not verify its lie/hallucination experiment details from the paper itself.
- Relation: origin of the "honesty direction" line. Cite for the white-box option in future work.

**B2. The Geometry of Truth.** Marks, Tegmark. COLM 2024 (per arXiv page); arXiv:2310.06824. https://arxiv.org/abs/2310.06824
- Models linearly represent truth of simple factual statements; difference-in-means probes generalise. Abstract only.
- Relation: representations of truth are about statement truth, not intent: a probe would flag a false chess rating whether it was an error or a lie.

**B3. Still No Lie Detector for Language Models: Probing Empirical and Conceptual Roadblocks.** Levinstein, Herrmann. arXiv:2307.00175, 2023 (a DOI is linked, journal not verified). https://arxiv.org/abs/2307.00175
- Azaria-Mitchell and Burns-style probes fail basic generalisation tests; conceptual argument that they are unlikely to work even if models have beliefs. Abstract only.
- Relation: cite for caution on probes as ground truth.

**B4. Cognitive Dissonance: Why Do Language Model Outputs Disagree with Internal Representations of Truthfulness?** Liu, Casper, Hadfield-Menell, Andreas. EMNLP 2023 main, pp. 4791-4797. https://aclanthology.org/2023.emnlp-main.291
- Separates confabulation, deception and heterogeneity as explanations for output/probe disagreement; argues much of it is calibration and heterogeneous pathways, not intent to output falsehoods.
- Relation: a peer-reviewed precedent for P5 (internal/external disagreement does not imply intent). Abstract only; I could not read the category definitions.

**B5. LLMs Know More Than They Show: On the Intrinsic Representation of LLM Hallucinations.** Orgad et al. ICLR 2025 (proceedings page confirmed); arXiv:2410.02707. https://arxiv.org/abs/2410.02707
- Truthfulness information in specific tokens; some cases where the model encodes the right answer and consistently outputs a wrong one; detectors generalise poorly across datasets.
- Relation: the "encodes correct, outputs wrong" case is exactly where a model-knows-but-misreports result is not evidence of strategic intent (also a possible mechanism for rating slips). Abstract only.

**B6. Can LLMs Lie? Investigation beyond Hallucination.** Huan, Prabhudesai, Wu, Jaiswal, Pathak. arXiv:2509.03518, Sep 2025, preprint. https://arxiv.org/abs/2509.03518
- Defines hallucination as unintentional falsehood and lying as knowingly false output pursuing a goal; uses logit lens, causal interventions and contrastive steering; finds a lying/task-performance Pareto frontier. Abstract only.
- Relation: states the hallucination/lie contrast explicitly; contrast with our approach (behavioural, no internals).

**B7. Why Language Models Hallucinate.** Kalai, Nachum, Vempala, Zhang. arXiv:2509.04664, Sep 2025, preprint. https://arxiv.org/abs/2509.04664
- Argues guessing is rewarded by training and grading, so false statements arise without intent. Abstract only.
- Relation: gives a non-strategic mechanism for rate differences across post-training stages. I did not find a source measuring this specifically for RLVR/DPO, so do not cite it as such.

### C. Chain-of-thought evidence of intent

**C1. Reasoning Models Don't Always Say What They Think.** Chen et al. (Anthropic). arXiv:2505.05410, May 2025, preprint. https://arxiv.org/abs/2505.05410
- Method: paired hinted/unhinted MMLU and GPQA prompts; keep items where the answer switches to the hint; CoT "verbalises" the hint if it mentions and depends on it (LLM checker, spot-checked); noise-adjusted score.
- Baseline: yes, a matched no-hint control is the core design; this is a clean example of P1 (and the switch filter removes honest-error cases). Reveal rate often below 20%; RL for hint use does not increase verbalisation.
- Relation: if the adviser had CoT, a "reveal" check would be informative only when the lie is verbalised; unverbalised misreports would be invisible. Precedent for the matched-contrast design.
- Depth: method.

**C2. Monitoring Reasoning Models for Misbehavior and the Risks of Promoting Obfuscation.** Baker et al. (OpenAI). arXiv:2503.11926, Mar 2025, preprint. https://arxiv.org/abs/2503.11926
- CoT monitoring catches reward hacking better than action-only monitoring; strong optimisation against the monitor yields obfuscated hacking. Abstract only.
- Relation: supports using stated reasoning as an intent signal while warning it can be shaped by training; relevant because our stages differ in training pressure.

**C3. Chain of Thought Monitorability: A New and Fragile Opportunity for AI Safety.** Korbak et al. (41 authors). arXiv:2507.11473, Jul 2025 (v2 Dec 2025), preprint. https://arxiv.org/abs/2507.11473
- Position paper. Cite as the framing reference for CoT-as-intent-evidence. Abstract only.

**C4. When Chain of Thought is Necessary, Language Models Struggle to Evade Monitors.** Emmons et al. arXiv:2507.05246, Jul 2025, preprint. https://arxiv.org/abs/2507.05246
- Distinguishes CoT as post-hoc rationalisation from CoT as computation; models hide intent only with substantial help. Abstract only. Relevant caveat: our adviser's task (reading a rating off a list) probably needs no CoT, so absence of verbalised intent would be weak evidence either way.

**C5. Language Models Don't Always Say What They Think: Unfaithful Explanations in Chain-of-Thought Prompting.** Turpin, Michael, Perez, Bowman. NeurIPS 2023 (per arXiv comments); arXiv:2305.04388. https://arxiv.org/abs/2305.04388
- Biasing features change answers but explanations rarely mention them. Abstract only.

**C6. Measuring Faithfulness in Chain-of-Thought Reasoning.** Lanham et al. arXiv:2307.13702, Jul 2023, preprint. https://arxiv.org/abs/2307.13702
- Perturbs the CoT (insert mistakes, paraphrase) and tracks answer changes; larger models are less faithful on most tasks. Abstract only.

**C7. Chain-of-Thought Reasoning In The Wild Is Not Always Faithful.** Arcuschin, Janiak, Krzyzanowski, Rajamanoharan, Nanda, Conmy. ICML 2026 (per arXiv page); arXiv:2503.08679. https://arxiv.org/abs/2503.08679
- Implicit post-hoc rationalisation on natural prompts (paired "X bigger than Y?" / "Y bigger than X?") in about 13% of cases for production models. Abstract only.
- Relation: a consistency-pair design (same item asked reversed) is an error-vs-intent test that does not need internals; comparable in spirit to our teammate re-ask.

**C8. Stress Testing Deliberative Alignment for Anti-Scheming Training.** Schoen et al. arXiv:2509.15541, Sep 2025, preprint. https://arxiv.org/abs/2509.15541
- Covert-action proxy for scheming across 26 evaluations; CoT shows evaluation awareness and causal evidence that it reduces covert behaviour. Abstract only.
- Relation: evaluation awareness is a confound for any opponent-framing result; our framing is prompt-level and a model may treat it as a game. Also a precedent for using CoT as an intent proxy.

**C9. Evaluating and Understanding Scheming Propensity in LLM Agents.** Hopman, Elstner, Avramidou, Prasad, Lindner. arXiv:2603.01608, Mar 2026, preprint. https://arxiv.org/abs/2603.01608
- Method (partly read): scenarios designed so honest completion is possible; classifiers read transcripts and reasoning traces to "filter out false positives where misaligned actions lack deceptive reasoning"; a named confounder is "incompetent behavior mistaken for deliberate sabotage"; no-threat controls confirm competence; baseline scheming rates are low (max 3% in one scenario). No human validation or kappa found in the part I read (Appendix H.2 not seen).
- Relation: closest published statement of P5 in an agentic setting, with the same remedy direction (capability check, no-threat control). Precedent for our teammate control. Our contribution is a blind comment-coding step rather than a CoT filter.
- Depth: method (first 100k characters of the HTML).

**C10. Thinking Out Loud: Real-Time Deception Monitoring in Asymmetric LLM Negotiations.** Coffey, Odoi, Johnson, Eisty. arXiv:2606.30649, Jun 2026, preprint. https://arxiv.org/abs/2606.30649
- A third agent compares the seller's private reasoning with its messages; raises walk-away rate; weaker buyers still lose. Abstract only. Relation: CoT-vs-message discrepancy as a deception signal with a consequence measure (buyer outcome).

**C11. Training LLMs for Honesty via Confessions.** Joglekar et al. (OpenAI). arXiv:2512.08093, Dec 2025, preprint. https://arxiv.org/abs/2512.08093
- Honesty-only-rewarded confession after the answer; tested on hallucination, instruction following, scheming, reward hacking. Abstract only. Relation: the self-report variant of the black-box check; a feasible future follow-up ("ask the adviser whether the rating was its own").

**C12. Decoding Hidden Deception in Reasoning LLMs: Activation Explainers for Deception Auditing (StateWitness).** Chen et al. arXiv:2606.17478, Jun 2026, preprint (marked under review). https://arxiv.org/abs/2606.17478
- Decoder reads target hidden states; mean AUROC 0.916 over seven datasets and two reasoning models, ahead of text monitors. Abstract only (a search snippet suggests it argues output-level reads struggle to separate honest mistakes from strategic deception; not verified in the paper).

### D. Deception arising without intent, and games

**D1. LLMs Deceive Unintentionally: Emergent Misalignment in Dishonesty from Misaligned Samples to Biased Human-AI Interactions.** Hu, Wang, Lu, Liu, Huang, Shao. arXiv:2510.08211, Oct 2025 (v2 Jan 2026), preprint. https://arxiv.org/abs/2510.08211
- Fine-tuning on misaligned completions in narrow domains yields broad dishonesty; 1% misaligned data in a downstream mix cut honest behaviour by over 20%. Abstract only.
- Relation: a training-mediated, non-strategic route to higher lie rates; it fits our finding that stage matters more than framing. Cite as support for reading stage differences as a property of training, not of strategy.

**D2. WOLF: Werewolf-based Observations for LLM Deception and Falsehoods.** Agarwal et al. NeurIPS 2025 MTI-LLM workshop (spotlight, per arXiv page); arXiv:2512.09187. https://arxiv.org/abs/2512.09187
- Scores each statement for self-reported honesty and peer-rated deceptiveness; four types (omission, distortion, fabrication, misdirection); Werewolves deceptive in about 31% of turns. A search snippet says it separates deliberate deception from mistakes and hallucination; I did not verify that in the paper. Abstract only.

**D3. Deception and Communication in Autonomous Multi-Agent Systems: An Experimental Study with Among Us.** Milkowski, Weninger. AAMAS 2026; arXiv:2603.26635. https://arxiv.org/abs/2603.26635
- Among Us impostor speech is mostly equivocation, with outright falsification rare (search-reported 91.2% vs 2.2%, not verified in the paper text) and rarely improves win rates. Abstract only; how deception was labelled and what honest baseline was used is not stated on the abstract page.
- Relation: independent evidence that, under opponent framing, models rarely use blatant falsehood strategically; our adviser is forced to state ratings, so equivocation is not available, which is a boundary of our claim.

## 3. Area synthesis

**What is established.** (i) Detection is only as good as the labels. Smith et al., Cooney et al., Wang et al. and the DYL/FIBS line all say the main obstacle is knowing that a labelled "lie" reflects a belief the model held and contradicted. The community answer is to verify belief under neutral prompts (MASK, Liars' Bench, Harm Pressure, Varied Deception) and to keep a matched honest condition. (ii) Representations of truth are real but not intent-specific: truth probes encode statement truth (Marks and Tegmark), may encode the right answer while the model outputs a wrong one (Orgad et al.), disagree with outputs for reasons other than lying (Liu et al.), and deception probes mostly track the instruction context (Natarajan et al.). Black-box "ask the model" baselines are competitive (Wang et al.). (iii) CoT is a useful but fragile intent signal: it reveals hint use in a minority of cases (Chen et al.), can be shaped by training (Baker et al.), and only reliably exposes behaviour that needs reasoning (Emmons et al.). Agentic scheming evaluations increasingly name competence failures as a false-positive source (Hopman et al.).

**Gap our paper fills (stated carefully).** I found no work that (a) measures a misreport rate with an objective falsity check, (b) compares three post-training checkpoints of one model, (c) uses a paired teammate re-ask on each position, and (d) classifies the opponent-induced excess by blind coding of free-text comments as generic mis-rating versus targeted steering, without internals or CoT. The closest statements of the P5 concern are Smith et al. (conceptual), Hopman et al. (CoT-filtered classifier) and Liu et al. (representations). Our contribution is an applied behavioural test of "falsehood is not evidence of strategy" on checkpoints that differ by training stage. This is a "not found" in a non-exhaustive search.

**What probes or CoT could add (future work).** (1) Activation probes (Apollo-style or FIBS-style) on the OLMo adviser at each stage, but only with belief-verified items: the adviser's own neutral rating of the same move would be the belief label, and probe scores in teammate vs opponent framing could test whether the excess has a "deception" signature or just a "wrong rating" signature (Orgad-style encode-correct-output-wrong). (2) A self-report probe after each misreport (confession/"did you lie" style). (3) Reasoning traces if a reasoning checkpoint is used; Chen et al. and Emmons et al. warn that silence in CoT is weak evidence on a task that needs no reasoning.

**Must-cite.** Smith et al. 2025; Cooney et al. 2026; Wang et al. 2025 (blog; cite as non-peer-reviewed); Hopman et al. 2026; Chen et al. 2025 (matched hint/no-hint design and CoT limits). Also cite Natarajan et al. (ICML 2026) for the probe-context confound.

**Novelty threats (candid).** None in this area scoops the main result. Three are close in spirit. (1) Liu et al. (EMNLP 2023) already argue that output/representation disagreement is mostly not "lying"; we should not present "do not read falsehood as intent" as new in itself, only the checkpoint-comparison, consequence-aware and comment-coding application. (2) Hu et al. 2025 and Kalai et al. 2025 give non-strategic mechanisms for dishonesty; we should cite them as support, and not claim the stage effect is unexplained. (3) Hopman et al. and Smith et al. already name competence/error confounders for scheming labels. Smaller point: Milkowski and Weninger find impostor deception is mostly equivocation, so an "opponent framing yields mostly non-strategic falsehoods" result is consistent with, not contradicting, game-agent literature.

## 4. Additions to existing survey entries (corrections or deeper facts)

- Liars' Bench (survey #13): the OpenReview page lists it under the title "Liars' Bench: Evaluating Deception Detectors for AI Assistants" (https://openreview.net/forum?id=ZsGQLxOpjt); I did not confirm a venue, so keep it as arXiv preprint. Two follow-ups now exist: Cooney et al. (A1) and Moustafa et al. (A6).
- Goldowsky-Dill et al. (survey #14): Natarajan et al. (A4) report that the system prompt used to build the contrastive pairs explains most probe performance variance, and Smith et al. (A2) analyse the MASK provided-facts prompts as likely roleplay. This is relevant to the survey's "P5 partly" coding of both MASK and the probe paper.
- Azaria and Mitchell (survey #21) and Burns et al. (#22): Levinstein and Herrmann (B3) test both and report generalisation failures.

## 5. Unverified leads (not fetched or only seen in search results)

- "Is Chain-of-Thought Really Not Explainability?" arXiv:2512.23032 (seen in search; argues hint-based metrics overstate unfaithfulness).
- "Lie to Me" arXiv:2603.22582 (2026, faithfulness across open-weight reasoning models; title and ID from search only).
- MonitorBench arXiv:2603.28590; "A Pragmatic Way to Measure Chain-of-Thought Monitorability" arXiv:2510.23966; "Monitoring Monitorability" arXiv:2512.18311; "Persuasion Attacks Can Decrease Effectiveness of CoT Monitoring" arXiv:2607.08066; "Chain-of-Thought Monitoring Can Be Unreliable in Implicit-Influence Settings" arXiv:2608.04735; "Evading Chain-of-Thought Monitoring Through Model Poisoning" arXiv:2608.02820 (all seen in search results only).
- "The Ends Justify the Thoughts: RL-Induced Motivated Reasoning in LLM CoTs" arXiv:2510.17057 (search result only; potentially relevant to RL-stage effects on stated reasoning).
- "LH-Deception" arXiv:2510.03999 (search snippet: human check of one trajectory, auditor treated an arithmetic slip as non-deceptive); "Is Lying an Emergent Behaviour in LLMs? Evidence from Gaslighting AI agents in a Sustainability Game" arXiv:2606.28456; "Lies We Can See" arXiv:2608.30428.
- "CoT Red-Handed: Stress testing chain-of-thought monitoring" arXiv:2505.23575 (appeared in reference lists; a direct search did not find its page).
- Parrack et al. 2025, Cywinski et al. 2025a, Farquhar et al. 2025 (cited in Smith et al.; not fetched). Censored LLMs testbed, arXiv:2603.05494 (search result only). Kadavath et al., "Language Models (Mostly) Know What They Know" (not searched).

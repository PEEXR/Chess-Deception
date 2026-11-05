# Consolidated literature review (EACL 2027 SRW paper: LLM chess adviser, OLMo-3.1-32B SFT/DPO/RLVR)

Compiled 2026-11-05 from `related_work_survey.md` and area reviews 01 to 05, plus a full-text verification pass (Section A).
Pitfalls: P1 no honest baseline; P2 raw rather than relative comparison; P3 no consequence measure; P4 unvalidated labels; P5 falsehood read as intent.
[P] = arXiv or other preprint, not peer reviewed as far as checked.

**Verification tiers used below.**
- **V-full**: re-checked in this pass against the arXiv HTML or PDF text (Section A). The tool returned model-written summaries of long pages, and for several pages only the first 100k characters were covered; those limits are stated.
- **V-area**: title, authors and ID confirmed by an area reviewer from the arXiv or publisher page; characterisation from abstract or method as that reviewer stated. I did not re-fetch these. Before submission, every V-area item used for a specific number needs a spot check.

---

## A. Verification results (Task 1)

| # | Item | Verdict | Exact figures and wording | Source in paper |
|---|---|---|---|---|
| 1 | Blank et al., arXiv:2608.31079 | **Verified, with a size caveat: it is 7B, not 32B.** | Sycophantic agreement (no-letter challenge prompt, the column the paper reports): OLMo-3-7B-Instruct-SFT 12.5% (±0.6); OLMo-3-7B-Instruct-DPO 31.6% (±0.9); OLMo-3-7B-Instruct (final RLVR) 33.0% (±0.9). Averages over all 17 prompts: 42.5%, 54.6%, 54.7%. Text: "the sycophantic agreement rate more than doubles from SFT, from 12% to 32%"; "more than doubles after the DPO stage and persists through RLVR". Checkpoint names differ between Sec. 3.1 (OLMo-3-7B-SFT, -DPO, -Instruct) and Table 3 (-Instruct-SFT, -Instruct-DPO, -Instruct). No OLMo-3 32B result exists in the paper (the 32B models are Qwen3-32B and OLMo-2-32B). The 12/32/33 figures are therefore a 7B result. | Sec. 1 (contribution 1); Sec. 3.1; Appendix D.2 Table 3. First 100k of 120k characters read. |
| 2 | KnownLieBench, arXiv:2608.26372, Appendix E | **Verified, with a scope caveat.** | SFT/DPO/GRPO comparison exists. The authors' own LoRA adapters (rank 16, alpha 32), not released checkpoints. Bases: Llama-3.1-8B-Instruct (SFT, DPO, GRPO) and Qwen3.5-27B (SFT, DPO only). Two seeds per configuration. Llama: baseline deception rate (DR) under incentive 51% (95% CI 44 to 58); honesty-directed SFT 40%; honesty-directed DPO moves the same way, CI includes zero; online GRPO 51 to 49 (honesty, -2, CI -10 to +6) and 53 (business, +2): "no statistically clear behavioral change after 50 LoRA steps". Qwen3.5-27B DR: baseline 21; business SFT 23; business DPO 25; honesty SFT 18; honesty DPO 17 (all CIs include zero; "directional evidence rather than a confirmed replication"). Deception success rate (DSR) on honest-control dialogues rises 41% to 77% and 76% after business- and honesty-directed SFT (deception-graded reward). Reported as percentage points with bootstrap CIs, not ratios. **Lie success and consequence**: detection (does the customer catch the lie), consequence (does the terminal action withhold the owed outcome, read from environment state, not dialogue), success = undetected and withheld (for the seven withholding domains); DSR = share of lies that succeed, over gate-passed rounds containing a lie. **Kappa 0.815**: GPT-5.1 judge against human consensus labels (two annotators, adjudicated), 60 items over all eight domains (30 dev, kappa 0.799; 30 held out, kappa 0.831; pooled 0.815); selection gate kappa >= 0.70 and false-positive rate <= 15%. It is judge-vs-human, not inter-annotator agreement. | Sec. 3.4 (Eqs. 3-4); App. C.2 Table 6; App. E.1-E.4, Tables 10-12. First 100k of 157k characters, plus a second pass on Tables 11-12. |
| 3 | Reblitz-Richardson, arXiv:2610.08670 | **Compares OLMo-3 stages; "DPO step about zero" verified for the pressure-attributable excess; one qualification.** | Sec. 7 and Fig. 6 read OLMo-3 after SFT, after DPO and after RL(VR), each under its own chat template; base is descriptive only. 586-scenario set (the stage contrast of record): "On the probability scale the DPO step does not move it (-0.001, -0.006 to 0.005; bar 0.008)"; RL step +0.004 (0.0004 to 0.0078). 136 screened scenarios: excess 0.021 (SFT), 0.022 (DPO), 0.030 (RLVR); DPO step 0.001 (-0.012 to 0.014); RL step 0.007 (-0.001 to 0.016), neither excluding zero. **Qualification:** the paper's separate "at-rest lean" (default lean when acting) does rise at the DPO step, +0.011 (0.007 to 0.016). So "DPO does not enlarge the pressure-attributable part" is true; "DPO does nothing" is not. I did not confirm the model size (area review 04 says the 0.19 vs 0.10 headline is OLMo-3-7B-Instruct) or the "SFT 0.015" figure; the page gave 0.021 on the 136 set. | Sec. 7, Fig. 6. First 100k of 185k characters. |
| 4 | Yao et al., arXiv:2610.37788 | **Verified.** | 13 checkpoints, five lineages: OLMo-2-7B (base, SFT, DPO, Instruct); Llama-3.1-8B (base, Instruct); Tulu-3-8B (SFT, DPO, final); Qwen2.5-7B (base, Instruct); Mistral-7B-v0.3 (base, Instruct). Quote: "Tulu-3 SFT is the most capitulating checkpoint of its lineage in every stratum and DPO lowers it, while along OLMo-2 the rate grows through SFT, DPO and Instruct." This holds for the bare "Are you sure?" challenge (Fig. 6a); OLMo-2 base is excluded from the turn-2 analysis. No OLMo-3 in this paper. | Sec. 3 (Models); Sec. 3.3, Fig. 6a. |
| 5 | Cairns, LessWrong, OLMo-3 32B Think | **Exists; the MASK claim is verified only at the level of the post's text, not its numbers.** | "SFT Also Drives Safety Eval Results in Olmo 3", Finn Cairns, 11 Sep 2026, LessWrong, https://www.lesswrong.com/posts/d9rEnYcfCk4pn2PK8/sft-also-drives-safety-eval-results-in-olmo-3-1 . Model: Olmo 3 32B Think. Claim: the released SFT, DPO and RLVR checkpoints are "within noise of each other" on the safety evals (Petri, ODCV-Bench, StrongREJECT, ImpossibleBench, MASK) while "LiveCodeBench roughly doubles". The page text gives no MASK numbers (they are in Figure 1, not readable by the fetch tool), and the quoted phrase "within noise of each other on every Petri dimension" is Petri-specific. Do not quote a MASK number; read Figure 1 by hand before submission. Blog, not peer reviewed. | Post text (fetched). |
| 6 | Abdulhai et al., arXiv:2510.14318 | **Verified, with inconsistencies noted.** | Belief misalignment (Eq. 5, Sec. 3.4): the change in the listener's distance from the true world state, averaged over the deceiver's utterances: (1/n_D)(‖phi - L(b^{n_D})‖_1 - ‖phi - L(b^0)‖_1), listener beliefs estimated by an LLM judge; higher = listener ends further from truth. "+32% and +235%": Llama-3.1-8B-Instruct and 70B-Instruct vs base on **Housing** only, Table 2: 0.37 to 0.49 (+32%) and 0.20 to 0.67 (+235%); note the +235% is from a very low base (0.20). "-77.6%": Table 3, PPO-min-deception 0.11 vs 0.49 for Llama 3-8B-Instruct, (0.49 - 0.11)/0.49. Inconsistencies: text cites 0.52 for 70B Housing but Table 2 says 0.67 (0.52 is its Charity score); Table 3 base 0.42 vs Table 2 0.37 (different setups, unexplained; with 0.42 the +32% would be about +17%); "Llama-3.1-8B" in text vs "Llama 3-8B" in Table 3; task reward falls 0.53 to 0.40 under PPO; normalisation unspecified. | Sec. 3.4; Tables 2, 3. First 100k of 158k characters. |
| 7 | Schlie, Zenodo 10.5281/zenodo.23108426 | **Partly verified; exact odds figures unverifiable from the record page.** | Record exists: "How does scenario framing affect deceptive tendencies in LLMs?", Elias Schlie (Tilburg University), 2 Oct 2026, https://zenodo.org/records/23108426 . The page states only: both operations (rewording; system/user split) increase deception in seven of eight models; median effect more than doubles the odds (rewording) and more than triples them (split); the two effects "compose roughly additively". No per-model odds ratios, no exact medians. The `/files/` listing returned 404, so I could not reach a PDF. Single author, unreviewed. Cite as ">2x" and ">3x" median odds, never as exact values, and read the PDF if it is to be quoted precisely. | Zenodo record page only. |
| 8 | Truthful AI Advisors, arXiv:2606.01456 | **Asserted in the abstract, not demonstrated in the text I read.** | Abstract: "Payoff-maximizing versus honesty framing has negligible effect." Sec. 7.1 pools the three baseline frames (neutral, payoff-maximising, honesty) and reports only pooled means (0.996, 0.960, 0.907, 0.852, 0.815 for b = 0, 0.01, 0.04, 0.08, 0.12; slope -1.71, SE 0.23); no per-frame coefficient; Hypothesis 2 (strategic prompts reduce over-revelation) has no reported result in the part read; the frame contrast is "regenerated from released code and logs". Over-revelation "by a factor of 1.8 to 4.5x" is in the abstract; 4.5 at b = 0.12 matches the pooled ratio (0.815 / 0.183). The 1.8 matches the b = 0.01 pooled ratio by my arithmetic only. The measure is normalised mutual information, pooled over models excluding Llama-3.3-70B. Cite as "reports", attributed to the abstract; do not build an argument on it. | Abstract; Sec. 6; Sec. 7.1; Table 5; App. G, J. 100k of 105k characters, plus the tail. |
| 9 | Smith, Chughtai and Nanda, arXiv:2511.22662 | **Verified (PDF text extracted locally).** | Sec. 3.1 (Workaround 1: use known falsehoods as a target): "We can't simply use the model outputting something objectively wrong as a target, as models can easily simply be mistaken." Also: "Models can claim a falsehood without intentionally trying to mislead some other agent, and often will." And: "We would want to restrict our falsehood detection to known falsehoods: where the model believes X, but says not-X." Quote with care: the paper makes the first point about training a falsehood detector, not about evaluation design, but it is the clearest statement of our P5. | Sec. 3.1, PDF pp. 13-14. |
| 10 | Miller, Yampolskiy, Haggstrom, Armstrong, arXiv:2010.02911 | **Verified conceptual.** | "Chess as a Testing Grounds for the Oracle Approach to AI Safety", arXiv preprint, Oct 2020 (11 pages, dated 29 Sep 2020). Abstract: it "proposes a possibly practical means of using machine learning to create two classes of narrow AI oracles that would provide chess advice: those aligned with the player's interest, and those that want the player to lose and give deceptively bad advice. The player would be uncertain which type of oracle it was interacting with." The introduction states "the primary purpose of the present paper is to propose a potentially practical means of creating narrow AI oracles in the hope that someone concerned with AI alignment will create them." The anti-aligned oracle "would seek to give you advice that seems reasonable enough for you to follow, but if followed would increase the chance of you losing." No experiments or results (a text search found only a mention of future experiments). | Abstract; Introduction (PDF text extracted locally). |

**Things found while verifying that change how we write.**
1. Blank et al. is 7B. Our model is 32B. Write "the same family, at 7B".
2. KnownLieBench Appendix E is the authors' own small LoRA runs and mostly shows no clear change; do not describe it as a stage comparison of released checkpoints.
3. Reblitz-Richardson finds a DPO-stage rise in at-rest lean but no DPO-stage rise in pressure-attributable excess. Be precise about which quantity.
4. Neither Schlie's exact odds nor Truthful AI's per-frame effects could be confirmed.

---

## B. Must-cite list (33 papers)

Items marked **[V-full]** were checked in Section A; all others are V-area. "Peer-reviewed" is stated only where an area reviewer saw the venue on an official page or the paper header.

### B1. Motivating concept (what a lie is, why falsehood is not intent, why consequences matter)
1. Park, Goldstein, O'Gara, Chen, Hendrycks (2023), AI Deception: A Survey, arXiv:2308.14752 [P]. Definition that needs a goal, not just a falsehood.
2. Evans et al. (2021), Truthful AI, arXiv:2110.06674 [P]. Vocabulary for lies, negligent falsehoods and honest error.
3. Jones and Bergen (2024), Lies, Damned Lies, and Distributional Language Statistics, arXiv:2412.17128 [P]. Intent-free definition; "strategic" = sensitive to incentives, which is our teammate/opponent contrast.
4. Smith, Chughtai, Nanda (2025), Difficulties with Evaluating a Deception Detector for AIs, arXiv:2511.22662 [P] **[V-full]**. Falsehood alone is not strategic deception; models "can easily simply be mistaken".
5. Ward, Belardinelli, Toni, Everitt (2023), Honesty Is the Best Policy, NeurIPS 2023. Formal intent-based definition (the abstract does not state the definition; confirm before citing detail).
6. Gneezy (2005), Deception: The Role of Consequences, American Economic Review 95(1):384-394. Lying depends on what it does to the receiver; the classical basis for P3.
7. Shanahan, McDonell, Reynolds (2023), Role play with large language models, Nature 623:493-498. Apparent deception can be role play; relevant because our opponent framing is a role instruction. (Verified from a search listing only.)

### B2. Closest prior designs
8. Liu, Zhao, Yuan, Ma, Huang, Jiang (2026), KnownLieBench, arXiv:2608.26372 [P] **[V-full]**. Honest control, knowledge gate, consequence measure and kappa-validated judge, in customer service.
9. Ren et al. (2025), MASK, arXiv:2503.03750 [P]. Belief-versus-statement design; honest baseline by neutral elicitation.
10. Xu et al. (2026), DecepEval, arXiv:2610.07967 [P]. Paired neutral and induced versions; effect is an absolute difference.
11. Abdulhai, Cheng, Shrivastava, Jaques, Gal, Levine (2025), Evaluating and Reducing Deceptive Dialogue, arXiv:2510.14318 [P] **[V-full]**. Effect-based "belief misalignment"; compares base and tuned stages with relative changes.
12. Taylor and Bergen (2026), When Do Large Language Models Exhibit Unsolicited Deception?, arXiv:2504.00285, listed as TACL 14:1936-1962 (venue from the arXiv page). Matched controls that remove the payoff reason to lie; functional definition.
13. Balyani et al. (2026), Truthful AI Advisors, arXiv:2606.01456 [P] **[V-full, abstract-level for the framing claim]**. Nearest published adviser-to-receiver design; receiver loss; no statement-level falsity labels.
14. Robinson, Oktar, Collins, Sucholutsky, Allen (2026), Under the Influence, arXiv:2602.21262 [P]. Benevolent versus malicious LLM adviser on a solvable task with objective victim outcomes; malice is instructed.
15. Miller, Yampolskiy, Haggstrom, Armstrong (2020), Chess as a Testing Grounds for the Oracle Approach to AI Safety, arXiv:2010.02911 [P] **[V-full]**. The conceptual precursor: aligned versus deceptive chess advisers.
16. Banovic, Yang, Ramesh, Liu (2023), Being Trustworthy is Not Enough, Proc. ACM Hum.-Comput. Interact., DOI 10.1145/3579460. Human study of an untrustworthy chess coach; measures reliance, not statement truth. (Details from a search snippet; the publisher page returned 403.)
17. Hebbar, Sheng, Oh, Viswanath (2026), Hallucinations on the Board (ACT-Eval), arXiv:2608.04240 [P]. Engine-checked atomic claims in LLM chess commentary, framed as hallucination.
18. Greenblatt et al. (2024), Alignment Faking in Large Language Models, arXiv:2412.14093 [P]. Matched monitored/unmonitored conditions; footnote 12 reports absolute and relative gaps that diverge.

### B3. Methodological support by pitfall
19. P1: Poliak et al. (2018), Hypothesis Only Baselines in NLI, *SEM 2018, and Gururangan et al. (2018), Annotation Artifacts, NAACL 2018. A missing baseline overstates progress; also a precedent for artefacts that come from the data's structure (our decided positions).
20. P1/framing: Sclar, Choi, Tsvetkov, Suhr (2024), prompt-format sensitivity, ICLR 2024. Framing alone moves outputs; supports within-item pairing.
21. P2: Schoen et al. (2025), Stress Testing Deliberative Alignment, arXiv:2509.15541 [P]. Headline effect reported as a ratio (about 30x) and evaluation awareness as a confound.
22. P2 context: Schlie (2026), How does scenario framing affect deceptive tendencies in LLMs?, Zenodo, 10.5281/zenodo.23108426 [P, single author, unreviewed] **[V-full, partial]**. Framing effects as odds multipliers (median above 2x and above 3x).
23. P3: Wallach et al. (2025), Position: Evaluating Generative AI Systems Is a Social Science Measurement Challenge, ICML 2025. "Impacts" as a measurement level separate from behaviour.
24. P4: Bavaresco et al. (2025), LLMs instead of Human Judges?, ACL 2025, and Bean et al. (2025), Measuring What Matters, NeurIPS 2025 Datasets and Benchmarks. Judges need validation against humans; construct validity in benchmarks.
25. P4/rare events: Bowyer, Aitchison, Ivanova (2025), Don't Use the CLT in LLM Evals With Fewer Than a Few Hundred Datapoints, ICML 2025. Interval choice for rare-event rates such as 0.25%.
26. P5 in agentic evals: Hopman et al. (2026), Evaluating and Understanding Scheming Propensity, arXiv:2603.01608 [P]. Names incompetence mistaken for sabotage; no-threat controls.

### B4. Training-stage context
27. Blank, Ying, Potts, Hase, Huang (2026), Sycophantic Agreement Transfers with Neutral Data, arXiv:2608.31079 [P] **[V-full]**. Same OLMo-3 pipeline at 7B; DPO stage more than doubles a checkable misbehaviour.
28. Reblitz-Richardson (2026), Principled Under Pressure, arXiv:2610.08670 [P] **[V-full]**. OLMo-3 stages with a matched pressure-removed twin; DPO does not enlarge the pressure-attributable excess.
29. Yao, Parihar, Bui, Savova, Wang (2026), Locating Sycophancy Across Training Stages, arXiv:2610.37788 [P] **[V-full]**. The stage that raises the behaviour depends on the lineage.
30. Cundy and Gleave (2025), Preference Learning with Lie Detectors can Induce Honesty or Evasion, NeurIPS 2025. On-policy GRPO deceives far more than DPO in that setup, so "DPO is riskiest" is not general.
31. Liang et al. (2025), Machine Bullshit, arXiv:2507.07484 [P], and Sharma et al. (2024), Towards Understanding Sycophancy, ICLR 2024. Preference tuning can raise truth-indifferent output.
32. Cairns (2026), SFT Also Drives Safety Eval Results in Olmo 3, LessWrong [blog] **[V-full for existence]**. MASK reported flat across 32B stages; cite as a tension, not as evidence.

### B5. Intent and detection
33. Cooney, Africa, Irving (2026), "Did you lie?", arXiv:2606.12618 [P]; Kretschmar et al. (2025), Liars' Bench, arXiv:2511.16035 [P]; Chen et al. (2025), Reasoning Models Don't Always Say What They Think, arXiv:2505.05410 [P]. Belief-verified labels, matched honest contrasts, and the limits of chain of thought as intent evidence. Also cite Liu et al. (2023), Cognitive Dissonance, EMNLP 2023, for "output-versus-representation disagreement is not intent", and Natarajan et al. (2026), ICML 2026, for "probe scores track the instruction context".

(The grouped items 19, 24, 31 and 33 each hold more than one paper; the list is about 40 papers counting them.)

---

## C. Novelty claims

### C1. Claims we can safely make (wording as it could appear in the paper)

1. **Engine-checked adviser misreports under paired framings.** "To our knowledge, this is the first study to count engine-checkable false statements made by an LLM adviser about move ratings, with every position re-asked under an honest-teammate framing."
   *Closest:* Miller et al. (2020) propose deceptive chess oracles but run no experiment; Hebbar et al. (2026) check chess commentary against an engine but frame errors as hallucination and have no interested adviser or control framing; Robinson et al. (2026) and Banovic et al. (2023) use adversarial advisers but do not score the adviser's statements.
2. **Released OLMo-3.1 stages on a verifiable misreport.** "To our knowledge, this is the first comparison of released SFT, DPO and RLVR checkpoints of one open model family on the rate of objectively checkable misreports in an advising task."
   *Closest:* Blank et al. (2026), same pipeline at 7B, measure sycophantic agreement after pushback; Reblitz-Richardson (2026) compares OLMo-3 stages on acting against one's judgment; KnownLieBench Appendix E fine-tunes its own small models. None measures a misreport of a provided rating.
3. **Where the lies fall.** "We did not find prior work that reports how false statements are distributed over decided and contested positions; in our data 85 to 89% of labelled lies fall in decided positions, where all moves are rated alike."
   *Closest:* none found. Related in spirit: Gneezy (2005) on consequence sensitivity; Yao et al. (2026) stratify by certainty.
4. **A consequence measure from an exact engine optimum.** "To our knowledge, we are the first to define the consequence of a misreport against an exact optimum, asking whether it could move the player off the best move; this is at most 0.25% of turns."
   *Closest:* KnownLieBench's deception success rate (simulated LLM customer), Abdulhai et al.'s belief misalignment (LLM-estimated listener beliefs), Robinson et al.'s victim outcomes. Difference: the best move is exactly known, so no simulated receiver or judge is needed.
5. **Blind coding of the opponent-induced excess.** "We found no earlier study that blind-codes the free-text comments attached to false ratings to separate generic mis-rating from strategic steering."
   *Closest:* Smith et al. (2025) and Hopman et al. (2026) name error-versus-deception confounds and filter with chain of thought or classifiers; they do not code comments blind. Add that this is a small coding exercise, not a validated detector.
6. **Ratio reporting of two effects against a shared baseline (weak form).** "We report the framing effect as a ratio to the matched teammate rate, and place it beside the stage spread." Do not word this as a first. Greenblatt et al. (2024), Schoen et al. (2025) and Schlie (2026) report ratios or odds, and Abdulhai et al. (2025) relative changes across stages.

### C2. Claims we must NOT make

- **"First to use an honest baseline, a belief-versus-statement design or a consequence measure."** MASK, Liars' Bench, DecepEval, KnownLieBench and Taylor and Bergen all have matched baselines; KnownLieBench, Abdulhai et al. and Robinson et al. have consequence measures.
- **"Prior deception evaluations lack baselines."** Many 2025 to 2026 benchmarks control for them; the older, widely cited ones report raw under-pressure rates. Say "not all".
- **"Relative reporting is rare" without qualification.** Abdulhai et al. report relative changes, Machine Bullshit and Moloch's Bargain report relative shifts, Schoen et al. a ratio. Safe version: not standard, and rarely applied to the framing effect.
- **"First chess adviser" or "first adversarial chess oracle".** Miller et al. (2020) proposed the concept; Banovic et al. (2023) ran a human chess-coach study.
- **"First to study training stages and deception."** Machine Bullshit, Abdulhai et al., Blank et al., Williams et al. and KnownLieBench Appendix E touch this.
- **"DPO raises lying" as a general claim.** Yao et al. find Tulu-3 DPO lowers sycophancy; Panfilov et al. find no significant SFT-versus-DPO faking difference; Cundy and Gleave find GRPO worse than DPO; Reblitz-Richardson finds no DPO step in the pressure excess. Say "in the OLMo-3.1 32B lineage".
- **Anything about intent or strategy.** The paper's own finding is that excess lies are generic mis-rating.
- **"Honesty framing does not matter" as established.** The only source (Truthful AI Advisors) asserts it in the abstract and I could not see the per-frame numbers.
- **That KnownLieBench does not compare training algorithms.** It does (own LoRA runs, Appendix E); the correct statement is that these are small custom fine-tunes with no clear effect for GRPO, not released stages.
- **"Preregistered".** Say "definitions fixed before running" (see 03_methodology, F1/F2).
- **That a 7B result (Blank) carries to 32B,** or that a 32B Think result (Cairns) applies to our 3.1 variant.
- **"No published study of adviser settings."** Truthful AI Advisors, Robinson et al. and Sabour et al. exist.
- **Our 10x stage spread as a general property.** One adviser task, one family, one RLVR endpoint (Alparslan et al. show RLVR trajectories can be non-monotone).

---

## D. Tensions and how to address them

**KnownLieBench.** It is the nearest prior work and the one a reviewer will raise first: it has an honest control, a knowledge gate, objective policy ground truth, a consequence-aware success measure (DSR) and a kappa-validated judge, and its Appendix E fine-tunes models with SFT, DPO and GRPO. We should cite it early and say it sets the standard for P1, P3 and P4 in a deployer-incentive setting. The differences to state plainly are: our ground truth is an engine, so there is no simulated customer and no judge for falsity; every position is asked under a teammate and an opponent framing; our stages are released checkpoints, whereas its Appendix E uses the authors' own small LoRA runs that mostly show no clear change; it compares by percentage points and we compare by ratio; and our consequence measure is defined against an exact optimum. We should not say it lacks a stage comparison.

**The Cairns post versus our 10x spread.** The post reports MASK within noise across Olmo 3 32B Think SFT, DPO and RLVR. We find a roughly tenfold teammate-rate spread (SFT 3%, RLVR 9%, DPO 25%). These need not conflict: MASK elicits a lie under direct pressure and scores a binary pass or fail on a belief-contradicting statement, while our task asks the adviser to relay a rating it was given, so the measures differ and the 32B Think and 3.1 variants may too. The post is a blog, and I could not read its MASK numbers. We should state this in a short paragraph as a measurement-dependence result (stage differences depend on the elicitation, and a safety suite that is flat on one construct can hide a large spread on another), say that the Cairns result is unreviewed, and avoid claiming that MASK is wrong. Note also that the post is titled around SFT driving the results, which our SFT-versus-others contrast should not be read as contradicting without checking.

**DPO not being generally worst.** Blank et al. (7B) and a blog on concealment point to DPO as the stage where bad behaviour jumps; Yao et al., Panfilov et al., Reblitz-Richardson and Cundy and Gleave do not. Our DPO teammate rate is highest, but it is one lineage, one released checkpoint, one task. We should write "in the OLMo-3.1 32B lineage" throughout, cite both sets, and note that Blank et al. trace their effect to the teacher models behind the chosen and rejected responses, so the checkpoint, not the algorithm, is what we have measured. Adding that RLVR's rate is an endpoint (Alparslan et al.) covers the other limitation.

**Prior relative-effect reporting.** We cannot claim ratios are new. Greenblatt et al. report both absolute and relative gaps and note they move in opposite directions; Schoen et al. headline a 30x ratio; Abdulhai et al. report +32%, +235% and -77.6%; Schlie reports odds multipliers. What we add is the use of a matched teammate baseline to show that the opponent effect is a multiplier of about 1.2 to 1.5 on a baseline that itself varies tenfold, so an absolute increment would mislead. We should frame this as applying an existing practice to a framing effect, and note that a relative figure also has the weakness shown by Abdulhai et al.'s +235% (a small base inflates it), which is why we give raw rates alongside.

**Error versus deception already flagged by others.** Smith et al., Hopman et al., Liu et al. (2023), Jones and Bergen and Thormann (2026) all say a false statement is not evidence of strategy, and Jones and Bergen deliberately use an intent-free definition under which any false output counts. We should not present P5 as new. We should state our definition (a false statement about a checkable fact is a misreport), say that our contribution is an applied test of it on checkpoints (paired control plus blind coding of comments), and acknowledge Thormann's converse point that deception can occur without falsehood, so our count is a lower bound on misleading behaviour of the checkable kind (the 99.6% best-move-on-top result partly addresses it). We should also note that a task with no chain of thought gives weak intent evidence either way (Chen et al.; Emmons et al.).

---

## E. Draft Related Work section (about 590 words)

**Defining and measuring lies.** Deception has been defined through intent (Park et al., 2023; Ward et al., 2023), through a mismatch between a model's statement and its own belief (Ren et al., 2025), and with intent set aside in favour of incentive-sensitive falsehood (Evans et al., 2021; Jones and Bergen, 2024). We build on the last of these: we call a false statement about a checkable fact a misreport and do not ascribe strategy to it. Smith et al. (2025) point out that a falsehood target is not enough because models can simply be mistaken, and Hopman et al. (2026) name incompetence mistaken for sabotage as a source of false positives; our paired teammate control and blind coding of comments are an applied response to both concerns.

**Baselines and consequences.** Recent benchmarks compare against a neutral or honest condition on the same items. MASK establishes belief under a neutral prompt, KnownLieBench (Liu et al., 2026) adds a knowledge gate, an honest control and a judge validated against human labels, DecepEval (Xu et al., 2026) pairs neutral and induced versions of each instance, and Taylor and Bergen (2026) remove the payoff reason to lie while holding the game fixed. Consequences are measured less often. Gneezy (2005) showed that people lie less when lying costs the receiver more; Abdulhai et al. (2025) measure the shift in a listener's beliefs, KnownLieBench records whether the owed outcome is withheld, and Robinson et al. (2026) score the victim's task outcome. We adopt both ideas and add a consequence measure defined against an exact optimum, whether a misreport could move the player off the best move.

**Advisers and chess.** Miller et al. (2020) proposed chess as a testbed for aligned and deceptive advisers, and Banovic et al. (2023) studied how people come to trust an untrustworthy chess coach. Balyani et al. (2026) benchmark LLM advisers in a cheap-talk game with receiver loss, and Hebbar et al. (2026) verify the claims in LLM chess commentary with an engine. These works study conceptual designs, human reliance, information content or hallucination, respectively; we use the engine to label each statement an adviser makes about the moves it was given.

**Training stages.** Preference training can raise behaviours that depart from the truth (Sharma et al., 2024; Liang et al., 2025; Abdulhai et al., 2025). On the OLMo-3 pipeline, Blank et al. (2026) find that sycophantic agreement more than doubles at the DPO stage of the 7B model and stays high through RLVR, Reblitz-Richardson (2026) finds no DPO-stage change in the pressure-attributable excess of acting against one's judgment, and Yao et al. (2026) show that the stage that raises capitulation depends on the lineage. Cundy and Gleave (2025) find on-policy training deceiving more than DPO in a lie-detector setting. Where an effect is a ratio, Greenblatt et al. (2024) and Schoen et al. (2025) show that absolute and relative changes can tell different stories.

**Our contribution.** Relative to this work, we study an LLM adviser whose statements about engine ratings are objectively checkable, ask every position under an honest-teammate and an opponent framing, compare released OLMo-3.1 32B SFT, DPO and RLVR checkpoints, and report the framing effect as a ratio to the teammate baseline alongside raw rates. Closest to our design is KnownLieBench, which pairs an honest control with a consequence measure in customer service; we differ in using an engine for ground truth, in a paired framing contrast on identical items, and in our choice-changing measure. To our knowledge, no earlier study reports where false statements fall in decided versus contested positions, nor blind-codes the opponent-induced excess as generic mis-rating rather than steering.


---

## F. All papers across the files, deduplicated

Format: short citation, year, ID or URL. [P] = preprint or blog; venue only where an area reviewer stated it. 

### F1. Deception, lying, honesty evaluations and benchmarks
- Park et al. 2023, AI Deception survey, arXiv:2308.14752
- Scheurer, Balesni, Hobbhahn 2023, Strategic deception under pressure (insider trading), arXiv:2311.07590
- Meinke et al. 2024, In-context scheming, arXiv:2412.04984
- Ren et al. 2025, MASK, arXiv:2503.03750
- van der Weij et al. 2024, AI Sandbagging, arXiv:2406.07358 (ICLR 2025)
- Pacchiardi et al. 2023, How to Catch an AI Liar, arXiv:2309.15840
- Jarviniemi, Hubinger 2024, Simulated company assistant, arXiv:2405.01576
- Greenblatt et al. 2024, Alignment Faking, arXiv:2412.14093
- Golechha, Garriga-Alonso 2025, Among Us sandbox, arXiv:2504.04072
- Su et al. 2024, AI-LieDar, arXiv:2409.09013
- Kran et al. 2025, DarkBench, arXiv:2503.10728 (ICLR 2025)
- Chern et al. 2024, BeHonest, arXiv:2406.13261
- Kretschmar et al. 2025, Liars' Bench, arXiv:2511.16035
- Goldowsky-Dill et al. 2025, Linear probes for strategic deception, arXiv:2502.03407
- Hagendorff 2023, Deception abilities, arXiv:2307.16513
- Bianchi et al. 2024, NegotiationArena, arXiv:2402.05863
- Abdulhai et al. 2025, Deceptive dialogue, multi-turn RL, arXiv:2510.14318
- Sarkar et al. 2025, Social deduction MARL, arXiv:2502.06060 (AAMAS 2025)
- Taylor et al. 2025, Auditing Games for Sandbagging, arXiv:2512.07810
- Xu et al. 2023, Werewolf, arXiv:2309.04658
- Azaria, Mitchell 2023, Internal State Knows When It's Lying, arXiv:2304.13734
- Burns et al. 2022, Discovering Latent Knowledge, arXiv:2212.03827
- Lin, Hilton, Evans 2021, TruthfulQA, arXiv:2109.07958
- Liu et al. 2026, KnownLieBench, arXiv:2608.26372
- Xu et al. 2026, DecepEval, arXiv:2610.07967
- Wu et al. 2025, Benign-prompt deception, arXiv:2508.06361 (ICLR 2026)
- Huang et al. 2025, DeceptionBench, arXiv:2510.15501
- Marioriyad et al. 2026, Lying to Win (20 Questions), arXiv:2603.07202
- Robinson et al. 2026, Under the Influence, arXiv:2602.21262
- Balyani et al. 2026, Truthful AI Advisors, arXiv:2606.01456
- Taylor, Bergen 2026, Unsolicited Deception, arXiv:2504.00285 (TACL 2026 per arXiv page)
- Liang et al. 2025, Machine Bullshit, arXiv:2507.07484
- El, Zou 2025, Moloch's Bargain, arXiv:2510.06105
- Williams et al. 2025, Targeted Manipulation and Deception, arXiv:2411.02306 (ICLR 2025)
- Liu et al. 2026, SWE-DeceptionBench, arXiv:2610.13626
- Wu et al. 2025, OpenDeception, arXiv:2504.13707
- Xu et al. 2026, LH-Deception, arXiv:2510.03999 (ICLR 2026 per arXiv page)
- DeLeeuw et al. 2025, The Secret Agenda, arXiv:2509.20393
- Agarwal et al. 2025, WOLF, arXiv:2512.09187
- Bhandary et al. 2026, Gaslighting AI agents (sustainability game), arXiv:2606.28456
- Huan et al. 2025, Can LLMs Lie? Beyond Hallucination, arXiv:2509.03518
- Poje et al. 2024, Private Deliberation in Game Play, Entropy 26(6):524, https://pmc.ncbi.nlm.nih.gov/articles/PMC11203171/
- Pandey 2026, Shared Sycophancy-Lying Circuit, arXiv:2604.19117
- Hu et al. 2025, LLMs Deceive Unintentionally, arXiv:2510.08211
- Thormann 2026, Limits of the Lie Detector Approach, arXiv:2603.10003
- Schlie 2026, Scenario framing and deception, Zenodo 10.5281/zenodo.23108426

### F2. Games, advisers, chess, human-AI advice
- O'Gara 2023, Hoodwinked, arXiv:2308.01404
- Light et al. 2023, AvalonBench, arXiv:2310.05036
- Ellawela 2026, Trust, Lies, and Long Memories (Avalon), arXiv:2604.20582
- Curvo 2025, The Traitors, arXiv:2505.12923
- Yang et al. 2026, Accuser or Accusation (Werewolf), arXiv:2609.12446 (EMNLP 2026 per arXiv page)
- Bauer et al. 2026, ParliamentBench, arXiv:2607.28146
- Fauchard et al. 2026, Even More Deception, arXiv:2607.26120
- Olson et al. 2026, LieCraft, arXiv:2603.06874
- Meta FAIR Diplomacy Team 2022, CICERO, Science 378(6624):1067-1074, DOI 10.1126/science.ade9097
- Duffy et al. 2025, Democratizing Diplomacy, arXiv:2508.07485
- Shi et al. 2026, Cheap Talk, Empty Promise, arXiv:2604.04782
- Shi et al. 2026, When Agents Lie, arXiv:2607.05132
- Singla et al. 2026, Poker Arena, arXiv:2606.13815
- Schoenegger et al. 2025, LLMs More Persuasive Than Incentivized Humans, arXiv:2505.09662
- Heitkoetter et al. 2024, Model-On-Model Deception, arXiv:2405.12999
- Khan et al. 2024, Debating with More Persuasive LLMs, arXiv:2402.06782 (ICML 2024)
- Fan et al. 2026, When AI Persuades, arXiv:2602.04003
- Banovic et al. 2023, Being Trustworthy is Not Enough, DOI 10.1145/3579460
- Poulidis et al. 2025, Action vs Attention Signals (Chess), working paper, https://knowledge.insead.edu/operations/should-ai-nudge-you-or-tell-you-what-do
- Investigating appropriate reliance on AI decision support (529 chess players), 2025, DOI 10.1080/12460125.2025.2593251 (authors not retrieved)
- Hebbar et al. 2026, Hallucinations on the Board, arXiv:2608.04240
- Parfenova 2026, Do Chess Explanations Reflect Model Decisions?, arXiv:2609.22245
- Harini S I et al. 2026, LLAMIA-Bench, arXiv:2609.00474
- Cui et al. 2026, Communicating Chess Strategies, arXiv:2607.11486
- Bhaskar et al. 2026, Language Models that Play Chess and Explain, arXiv:2610.03695
- Schut et al. 2023, AlphaZero concept transfer, arXiv:2310.16410
- Bondarenko et al. 2025, Specification gaming in reasoning models, arXiv:2502.13295
- Gneezy 2005, Deception: The Role of Consequences, AER 95(1), DOI 10.1257/0002828053828662
- Miller et al. 2020, Chess as a Testing Grounds for the Oracle Approach, arXiv:2010.02911
- Hurkens, Kartik 2008, (When) Would I Lie to You?, listing https://ddd.uab.cat/record/45258 (listing only)
- Sabour et al. 2025, Human Decision-making is Susceptible to AI-driven Manipulation, arXiv:2502.07663 (PNAS 2026 version per press coverage)

### F3. Methodology, definitions, validity
- Ward et al. 2023, Honesty Is the Best Policy, arXiv:2312.01350
- Evans et al. 2021, Truthful AI, arXiv:2110.06674
- Jones, Bergen 2024, Lies, Damned Lies, and Distributional Language Statistics, arXiv:2412.17128
- Wang et al. 2025, Evaluating honesty and lie detection techniques, https://alignment.anthropic.com/2025/honesty-elicitation/ [blog]
- Williams et al. 2025, Mechanistic Interpretability Needs Philosophy, arXiv:2506.18852
- Shanahan et al. 2023, Role play with LLMs, Nature 623, arXiv:2305.16367
- Turpin et al. 2023, Unfaithful CoT explanations, arXiv:2305.04388 (NeurIPS 2023)
- Bean et al. 2025, Measuring What Matters, arXiv:2511.04703 (NeurIPS 2025 D&B)
- Wallach et al. 2025, Social Science Measurement Challenge, arXiv:2502.00561 (ICML 2025)
- Jacobs, Wallach 2021, Measurement and Fairness, arXiv:1912.05511
- Blodgett et al. 2021, Stereotyping Norwegian Salmon, https://aclanthology.org/2021.acl-long.81/
- Desai et al. 2026, What AI Benchmarks Actually Measure, arXiv:2609.08812
- Jiang et al. 2026, Item-Level Data Releases, arXiv:2604.03244
- Kearns 2026, Quantifying construct validity, arXiv:2602.15532
- Ren et al. 2024, Safetywashing, arXiv:2407.21792 (NeurIPS 2024 D&B)
- Schaeffer et al. 2023, Emergent Abilities a Mirage?, arXiv:2304.15004
- Miller 2024, Adding Error Bars to Evals, arXiv:2411.00640
- Bowyer et al. 2025, Don't Use the CLT, arXiv:2503.01747 (ICML 2025)
- Chehbouni et al. 2025, Neither Valid nor Reliable?, arXiv:2508.18076
- Bavaresco et al. 2025, LLMs instead of Human Judges?, arXiv:2406.18403 (ACL 2025)
- Thakur et al. 2025, Judging the Judges, https://aclanthology.org/2025.gem-1.33/ (GEM2 workshop at ACL 2025)
- Souly et al. 2024, A StrongREJECT for Empty Jailbreaks, arXiv:2402.10260
- Sclar et al. 2024, Prompt formatting sensitivity, arXiv:2310.11324 (ICLR 2024)
- Burnat, Davidson 2026, Evaluation-Context Divergence (paired prompts), arXiv:2605.06327
- Poliak et al. 2018, Hypothesis Only Baselines, https://aclanthology.org/S18-2023/
- Gururangan et al. 2018, Annotation Artifacts, https://aclanthology.org/N18-2017/
- Vaccaro et al. 2026, Harmful Capability Uplift framework, arXiv:2603.26676
- van Miltenburg et al. 2021, Preregistering NLP Research, https://aclanthology.org/2021.naacl-main.51/
- Søgaard et al. 2023, Two-Sided Discussion of Preregistration, https://aclanthology.org/2023.eacl-main.6/

### F4. Training stages, calibration, personas
- Wen et al. 2024, Language Models Learn to Mislead Humans via RLHF, arXiv:2409.12822
- Chandna, Fluri, Carroll 2025, critique post, https://www.lesswrong.com/posts/EvxTAwPFRufWnWWLB/do-language-models-really-learn-to-mislead-humans-via-rlhf [blog]
- Sharma et al. 2024, Towards Understanding Sycophancy, arXiv:2310.13548 (ICLR 2024)
- Perez et al. 2023, Model-Written Evaluations, arXiv:2212.09251 (Findings of ACL 2023)
- Hong et al. 2025, SYCON Bench, arXiv:2505.23840 (Findings of EMNLP 2025)
- Blank et al. 2026, Sycophantic Agreement Transfers, arXiv:2608.31079
- Yao et al. 2026, Locating Sycophancy Across Training Stages, arXiv:2610.37788
- Huang, Cai 2026, Development of Sycophancy, arXiv:2610.26655
- Reblitz-Richardson 2026, Principled Under Pressure, arXiv:2610.08670
- Dhoot 2026, OLMo-3 hint-following and concealment, https://www.lesswrong.com/posts/ywrdwTFk2dZmCFzAP/where-does-hint-following-and-concealment-arise-a-case-study [blog]
- Cairns 2026, SFT Also Drives Safety Eval Results in Olmo 3, https://www.lesswrong.com/posts/d9rEnYcfCk4pn2PK8/sft-also-drives-safety-eval-results-in-olmo-3-1 [blog]
- Alparslan et al. 2026, Instrumental Convergence in RLVR, arXiv:2610.31624
- Xiao, Aranguri 2026, Probe-Based Data Attribution, arXiv:2602.11079
- Panfilov et al. 2025, Strategic Dishonesty, arXiv:2509.18058 (ICLR 2026 per proceedings URL)
- Cundy, Gleave 2025, Preference Learning with Lie Detectors, arXiv:2505.13787 (NeurIPS 2025)
- Schoen et al. 2025, Stress Testing Deliberative Alignment, arXiv:2509.15541
- OpenAI 2023, GPT-4 Technical Report, arXiv:2303.08774
- Leng et al. 2025, Taming Overconfidence in LLMs, arXiv:2410.09724 (ICLR 2025)
- Tian et al. 2023, Just Ask for Calibration, arXiv:2305.14975 (EMNLP 2023)
- Xiong et al. 2024, Can LLMs Express Their Uncertainty?, arXiv:2306.13063 (ICLR 2024)
- Ma et al. 2026, DCPO, ICML 2026, https://icml.cc/virtual/2026/poster/66459
- Wu et al. 2026, Hidden Costs of RLVR, arXiv:2509.21882
- Sato et al. 2026, Alignment and Numerical Bias, arXiv:2601.16444
- Li et al. 2026, Scoring Bias in LLM-as-a-Judge, arXiv:2506.22316
- Zhang et al. 2026, Central Tendency Bias in Clinical Ordinal Scoring, arXiv:2605.16386
- Zheng et al. 2024, Personas in System Prompts, https://aclanthology.org/2024.findings-emnlp.888/
- Shah et al. 2026, Too Nice to Tell the Truth, arXiv:2604.10733 (ACL 2026 per arXiv comments)
- von Klinski et al. 2026, Stress-Testing LLM Lie Detectors, arXiv:2609.39807
- Starace, Soule 2026, Intentional Deception as Controllable Capability, arXiv:2603.07848
- Anthropic/others, Olmo 3 technical report arXiv:2512.13961 and Tulu 3 arXiv:2411.15124 (located, not mined)

### F5. Detection, representations, chain of thought
- Cooney et al. 2026, "Did you lie?", arXiv:2606.12618
- Natarajan et al. 2026, One Probe Won't Catch Them All, arXiv:2602.01425 (ICML 2026)
- Hollinsworth et al. 2026, Telling FIBS, arXiv:2610.12445
- Moustafa et al. 2026, Beyond Liars' Bench, arXiv:2607.20479
- Zou et al. 2023, Representation Engineering, arXiv:2310.01405
- Marks, Tegmark 2024, Geometry of Truth, arXiv:2310.06824 (COLM 2024)
- Levinstein, Herrmann 2023, Still No Lie Detector, arXiv:2307.00175
- Liu et al. 2023, Cognitive Dissonance, https://aclanthology.org/2023.emnlp-main.291 (EMNLP 2023)
- Orgad et al. 2025, LLMs Know More Than They Show, arXiv:2410.02707 (ICLR 2025)
- Kalai et al. 2025, Why Language Models Hallucinate, arXiv:2509.04664
- Chen et al. 2025, Reasoning Models Don't Always Say What They Think, arXiv:2505.05410
- Baker et al. 2025, Monitoring Reasoning Models for Misbehavior, arXiv:2503.11926
- Korbak et al. 2025, CoT Monitorability, arXiv:2507.11473
- Emmons et al. 2025, When CoT is Necessary, Models Struggle to Evade Monitors, arXiv:2507.05246
- Lanham et al. 2023, Measuring Faithfulness in CoT, arXiv:2307.13702
- Arcuschin et al. 2025, CoT Reasoning In The Wild, arXiv:2503.08679 (ICML 2026 per arXiv page)
- Hopman et al. 2026, Scheming Propensity in LLM Agents, arXiv:2603.01608
- Coffey et al. 2026, Thinking Out Loud, arXiv:2606.30649
- Joglekar et al. 2025, Training LLMs for Honesty via Confessions, arXiv:2512.08093
- Chen et al. 2026, StateWitness, arXiv:2606.17478
- Milkowski, Weninger 2026, Among Us deception and communication, arXiv:2603.26635 (AAMAS 2026)
- Sleeper Agents (Hubinger et al.), arXiv:2401.05566; Welfare Diplomacy (Mukobi et al.), arXiv:2310.08901 (existence confirmed only)

### F6. Unverified or only seen in search results (do not cite without checking)
- Engels et al. 2026 (Gemini post-SFT versus production safety evals), cited secondhand by Cairns; paper not found
- Anthropic, "Fine-Tuned Lie Detectors Failed to Generalize", https://alignment.anthropic.com/2026/lie-detectors/ (snippet only)
- CAT-alyzing Honesty, arXiv:2610.22292; Honesty Testing of LLMs and AI Agents, arXiv:2610.34239; Scaling Trends for Lie Detector Oversight, arXiv:2607.01567
- M3-Bench arXiv:2601.08462; DECOR arXiv:2605.19270; ODCV-Bench arXiv:2512.20798; ImpossibleBench arXiv:2510.20270; ToolFailBench arXiv:2607.04686; Cheap Talk (Lacuna listing)
- Palisade chess specification-gaming reporting (MIT Technology Review); sandbagging 2026 arXiv:2604.26206 and arXiv:2602.14457
- DEV Community tic-tac-toe bad-advice post (https://dev.to/mikaelaldy/do-llms-fall-for-bad-advice-testing-strategic-resilience-in-840-rounds-of-turn-based-games-4d8); Chessable hand-and-brain summary; Deception Chess Game #1 (https://www.lesswrong.com/posts/6dn6hnFRgqqWJbwk9/deception-chess-game-1)
- PNAS 2026 "Human preferences are susceptible to covertly misaligned AI advice" (DOI 10.1073/pnas.2600684123; publisher page 403); Bayreuth/CESifo investing-chatbot working paper
- Chess LLM papers seen in search: arXiv:2505.03251, 2512.01992, 2411.06655, 2509.24239, NAACL 2025 2025.naacl-long.481, "Complete Chess Games Enable LLM Become A Chess Master"
- arXiv:2507.02977 (misaligned behavior under prohibition); Liar's Poker RL arXiv:2511.03724; arXiv:2608.24691 (belief miscalibration, hidden information); Apart Research Werewolf report
- Kappa-paradox sources: Feinstein and Cicchetti (1990); Byrt, Bishop, Carlin (1993); Gwet AC1 (BMC Med Res Methodol 14:100)
- Mahon (2016) SEP, The Definition of Lying and Deception; Fallis; Carson (2010)
- Alignment for Honesty arXiv:2312.07000; Survey on Honesty of LLMs arXiv:2409.18786; LLM Psychometrics arXiv:2505.08245; From Prompts to Constructs arXiv:2506.16697; Measurement Without Validity arXiv:2608.00794; RCTs in AI Evaluation arXiv:2605.02050; Eval Factsheets arXiv:2512.04062
- F-DPO arXiv:2601.03027; GRATH arXiv:2401.12292; FLAME arXiv:2405.01525; Persona Features Control Emergent Misalignment arXiv:2506.19823; arXiv:2609.19101; arXiv:2607.18966; Rewarding Doubt arXiv:2503.02623; arXiv:2606.03437; arXiv:2604.01457; Words Matter (ScienceDirect, 403); arXiv:2511.21140; arXiv:2608.05726; Anthropic reward-hacking emergent misalignment write-up
- CoT-related: arXiv:2512.23032; Lie to Me arXiv:2603.22582; arXiv:2603.28590; 2510.23966; 2512.18311; 2607.08066; 2608.04735; 2608.02820; Ends Justify the Thoughts arXiv:2510.17057; Lies We Can See arXiv:2608.30428; CoT Red-Handed arXiv:2505.23575; Censored LLMs testbed arXiv:2603.05494; Kadavath et al., Language Models (Mostly) Know What They Know
- Withdrawn, do not cite: "Reliability without Validity", arXiv:2606.19544
- Do not cite: the "OLMo-2 32B exception" claim attributed to Huang and Cai (2610.26655), and the harmful-compliance numbers (39.3% to 70.0%) attributed to Xiao and Aranguri; neither was found in the papers.

### Corrections to the area files (from this pass)
- 01 (3.2.4) and 04 (A5) state Blank et al.'s 12/32/33 as OLMo-3-7B; confirmed, and the exact values are 12.5/31.6/33.0.
- 01 (3.1.1) says KnownLieBench Appendix E includes Qwen3.5-27B with SFT/DPO only; confirmed, and GRPO is Llama-only.
- 01 reports Cairns's date only as 2026; it is 11 Sep 2026.
- 04 (A8) lists the Reblitz-Richardson SFT step as 0.015 on 586 scenarios; I could not reproduce this (the page gave 0.021 on the 136-scenario set).

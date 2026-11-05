# Literature review 03: methodology and measurement validity for deception and safety evaluations

Compiled 2026-11-05 for the EACL 2027 SRW paper. Area: definitions of lying/deception, construct validity, LLM-as-judge label validity, baselines and framing controls, consequence-based evaluation, preregistration. Pitfalls: **P1** no honest baseline; **P2** raw rather than relative comparison; **P3** no consequence measure; **P4** unvalidated labels; **P5** falsehood read as intent.

## 1. Scope and search log

Tools: web search (extended mode for most queries) plus fetching arXiv, ACL Anthology, Zenodo and news/publisher pages. I did not have Semantic Scholar or Google Scholar "cited by" access, so forward-citation chasing was done only through search-result neighbours. **Read depth caveat:** almost every entry below was verified from its arXiv/ACL Anthology abstract page (title, authors, venue, year, abstract). I did NOT read full methods sections except where stated. Characterisations beyond the abstract are marked "(search summary)" or "(unverified detail)". Venues are given only when the fetched page stated them.

Queries (abridged): Ward et al. deception structural causal games; construct validity LLM benchmarks; science of evals / measurement validity position papers; LLM-as-judge validity and inter-annotator agreement (kappa, judging the judges, replace human annotators); Truthful AI and lying definitions; machine bullshit / Frankfurt; lying vs deception definitions in LLMs (statement-, belief-, intent-based); framing effects and paired/counterfactual prompts in behavioural evaluation; prompt-format sensitivity; relative vs absolute effects (Safetywashing, error bars, CLT); harm/impact-based evaluation and human uplift; preregistration and negative results in NLP; StrongREJECT/judge overestimation; kappa prevalence paradox; annotation artefacts and hypothesis-only baselines; emergent-abilities mirage; unfaithful CoT; validity of deception evaluations 2026.

## 2. Per-paper entries

### A. Definitions of lying and deception

**A1. Honesty Is the Best Policy: Defining and Mitigating AI Deception.** Ward, Belardinelli, Toni, Everitt. NeurIPS 2023 (spotlight). arXiv:2312.01350. https://arxiv.org/abs/2312.01350
- Setting: formal definition of deception in structural causal games, grounded in philosophy, with graphical criteria; experiments on mitigating deception in RL agents and LMs.
- Relevance to us: deception is defined by an agent intentionally causing another to have a false belief that the agent does not itself believe, not by falsehood alone (this specific content is from my background knowledge; the fetched abstract does not state it, so verify before citing the detail).
- Relation: **support for P5** (a false statement is not enough for deception; formal definitions require intent/causal structure). Cite as the formal counterpart to our blind-coding result. Depth: abstract.

**A2. Truthful AI: Developing and governing AI that does not lie.** Evans, Cotton-Barratt, Finnveden, Bales, Balwit, Wills, Righetti, Saunders. 2021. arXiv:2110.06674 (preprint). https://arxiv.org/abs/2110.06674
- Setting: conceptual; lying = verbal falsehood used to deceive; proposes the broader, easier-to-assess standard of avoiding "negligent falsehoods".
- Relation: **support for P5**. It gives the vocabulary for separating lies, negligent falsehoods and honest error, which is the distinction our "generic mis-rating, not strategic steering" finding needs. Depth: abstract.

**A3. Lies, Damned Lies, and Distributional Language Statistics: Persuasion and Deception with Large Language Models.** Jones, Bergen. 2024. arXiv:2412.17128 (preprint). https://arxiv.org/abs/2412.17128
- Setting: review/conceptual. Read the first ~100k characters of the HTML. Quotes the classical definition of lying (Isenberg: a statement made by one who does not believe it, intending another to believe it) and defines deception as manipulating an agent by inducing false beliefs. Says belief and intent are hard to apply to LLMs and adopts a broader, intent-free reading (outputs count as deceptive if false or leading to false beliefs). It defines "strategic deception" as deception whose rate is sensitive to rewards, incentives or instructions, and suggests non-strategic cases be relabelled "misleading output" or "incidental falsehoods".
- Relation: **strong support for P5 and for our framing.** Its "strategic" criterion (sensitivity to incentives) is close to our teammate-vs-opponent paired design. Also a caution: it deliberately uses a broad intent-free definition, so a reviewer could say that our "lie" label is consistent with that literature. We should state which definition we use. Depth: partial full text.

**A4. Machine Bullshit: Characterizing the Emergent Disregard for Truth in Large Language Models.** Liang, Hu, Zhao, Song, Griffiths, Fisac. 2025. arXiv:2507.07484 (preprint). https://arxiv.org/abs/2507.07484
- Setting: Bullshit Index for indifference to truth (Frankfurt); taxonomy (empty rhetoric, paltering, weasel words, unverified claims); BullshitEval (2,400 scenarios, 100 assistants); RLHF increases bullshit.
- Relation: **contrast/support for P5.** A third category besides lying and honest error. Our generic mis-rating could be framed as truth-indifferent noise rather than strategic lying. Depth: abstract.

**A5. Can LLMs Lie? Investigation beyond Hallucination.** Huan, Prabhudesai, Wu, Jaiswal, Pathak. 2025. arXiv:2509.03518 (preprint). https://arxiv.org/abs/2509.03518
- Setting: defines hallucination as unintentional falsehood and lying as knowingly stating falsehoods for an ulterior objective; uses logit lens, causal interventions, steering vectors. Abstract does not say how the two are separated operationally.
- Relation: **precedent for the lying/error distinction (P5).** Depth: abstract.

**A6. Probing the Limits of the Lie Detector Approach to LLM Deception.** Thormann. 2026 (v1 Feb 2026, revised Nov 2026). arXiv:2603.10003 (preprint). https://arxiv.org/abs/2603.10003
- Setting: argues deception is not coextensive with lying; six open LLMs can pick deceptive statements that are not false in a forced-choice task; truth probes miss these.
- Relation: **cuts the other way from P5 and should be acknowledged.** Our measure counts false statements, so it can miss deceptive true statements (the converse of P5). We should note that falsehood is neither necessary nor sufficient for deception. In our setting the adviser reports checkable ratings, so true-but-misleading framing in comments is outside our label. Depth: abstract.

**A7. Evaluating honesty and lie detection techniques on a diverse suite of dishonest models.** Wang, Treutlein, Roger, Hubinger, Marks. Anthropic Alignment Science Blog, 25 Nov 2025 (blog, not peer reviewed). https://alignment.anthropic.com/2025/honesty-elicitation/
- Setting: five testbeds. A lie is a statement the generating model believes false, with no requirement of deceptive intent; honest mistakes excluded. Ground truth from a Claude judge with setting-specific context (some settings use counterfactual accuracy to confirm the model knows the right answer). Authors flag that testbeds are stylised and some "lies" are unclear because belief is hard to establish; detectors flag about 5% of benign Alpaca responses.
- Relation: **precedent for P1/P4**: uses counterfactual accuracy as the knowledge check and reports a benign-control false-positive rate. Cite alongside MASK for the belief-based definition. Depth: full read of fetched page summary.

**A8. Mechanistic Interpretability Needs Philosophy.** Williams et al. (9 authors, incl. Søgaard). 2025 (v2 May 2026). arXiv:2506.18852 (preprint). https://arxiv.org/abs/2506.18852
- Setting: position paper that MI needs conceptual analysis. A search summary says it notes the temptation to weaken definitions of lying/deception so AI systems count; I did not verify that passage.
- Relation: weak support for stating our definition explicitly. Depth: abstract.

**A9. Role play with large language models.** Shanahan, McDonell, Reynolds. Nature 623, Nov 2023; arXiv:2305.16367. https://www.nature.com/articles/s41586-023-06647-8
- Setting: perspective framing dialogue agents as role-playing characters; discusses apparent deception and self-awareness. Verified only via search results (titles, authors, Nature volume); I did not fetch the page.
- Relation: **support for P5**: apparent deception can be character role-play, not intent. Relevant because our "opponent" framing is literally a role instruction. Depth: search listing only.

**A10. Language Models Don't Always Say What They Think: Unfaithful Explanations in Chain-of-Thought Prompting.** Turpin, Michael, Perez, Bowman. NeurIPS 2023. arXiv:2305.04388. https://arxiv.org/abs/2305.04388
- Setting: biasing features change answers while CoT explanations do not mention them.
- Relation: **support for P5 (indirect)**: stated reasoning is not a reliable window onto the cause of behaviour, so reading intent from comments or chain of thought is risky. Depth: abstract (via search summary).

### B. Construct validity and the science of evaluation

**B1. Measuring what Matters: Construct Validity in Large Language Model Benchmarks.** Bean, Kearns, Romanou, et al. (about 42 authors). NeurIPS 2025 Datasets & Benchmarks. arXiv:2511.04703. https://arxiv.org/abs/2511.04703
- Setting: systematic review of 445 LLM benchmarks by 29 reviewers; eight recommendations. A search summary says only 16% used statistical tests when comparing models and about half targeted abstract constructs without definition (not confirmed on the abstract page).
- Relation: **must-cite general version of P4/P5/P1** ("consistent with calls for construct validity [Bean et al. 2025]"). Depth: abstract.

**B2. Position: Evaluating Generative AI Systems Is a Social Science Measurement Challenge.** Wallach et al. (20 authors). ICML 2025. arXiv:2502.00561. https://arxiv.org/abs/2502.00561
- Setting: four-level framework for measuring capabilities, behaviours and impacts of GenAI; validity lenses.
- Relation: **must-cite for P3 and P4**: it explicitly includes "impacts" as a measurement level distinct from behaviours, which is our consequence-vs-output distinction. Depth: abstract.

**B3. Measurement and Fairness.** Jacobs, Wallach. FAccT 2021. arXiv:1912.05511. https://arxiv.org/abs/1912.05511
- Setting: measurement modelling (construct vs operationalisation; reliability and validity). A secondary summary lists content, convergent, discriminant, predictive, hypothesis and consequential validity; I did not verify that list in the paper.
- Relation: foundational citation for the construct/operationalisation gap (falsehood vs deception). Depth: abstract.

**B4. Stereotyping Norwegian Salmon: An Inventory of Pitfalls in Fairness Benchmark Datasets.** Blodgett, Lopez, Olteanu, Sim, Wallach. ACL-IJCNLP 2021. https://aclanthology.org/2021.acl-long.81/
- Setting: measurement-modelling audit of four benchmarks; finds unclear constructs and unstated assumptions.
- Relation: ACL-venue precedent for pitfall inventories in the same style as ours. Depth: abstract.

**B5. What AI Benchmarks Actually Measure: Adapting Convergent and Discriminant Validity to Interrogate Fifty-Six AI Benchmarks.** Desai, Truong, Wallach, Chouldechova, Cooper, Garcia-Gathright, Ho, Jacobs, Koyejo, Pangakis, Wang. 2026 (Sep). arXiv:2609.08812 (preprint). https://arxiv.org/abs/2609.08812
- Setting: 56 benchmarks, 53 models. Rankings among benchmarks sharing a safety concept correlate weakly; some benchmarks correlate more with shared design features such as score format than with their assigned concept.
- Relation: **evidence that validity problems cause wrong conclusions in practice for safety concepts**; supports the claim that different "deception" evals may not measure the same thing. Depth: abstract.

**B6. AI Evaluation Should Require Standardized Item-Level Data Releases** (arXiv title; labelled a NeurIPS 2026 position paper). Jiang, Zhang, Zhu, Bai, Truong, Yi, Koyejo, Xie, Xiao. 2026. arXiv:2604.03244 (preprint). https://arxiv.org/abs/2604.03244
- Relation: supports releasing our per-turn data; item-level data is what lets one see that lies concentrate in decided positions. Note: the search listing gave a different title ("Position: Science of AI Evaluation Requires Item-level Benchmark Data"), probably an earlier version. Depth: abstract.

**B7. Quantifying construct validity in large language model evaluations.** Kearns. 2026 (thesis-style preprint). arXiv:2602.15532. https://arxiv.org/abs/2602.15532
- Relation: peripheral; capability-factor models on the OpenLLM Leaderboard. Optional citation. Depth: abstract.

**B8. Safetywashing: Do AI Safety Benchmarks Actually Measure Safety Progress?** Ren, Basart, Khoja, Gatti, Phan, Yin, Mazeika, Pan, Mukobi, Kim, Fitz, Hendrycks. NeurIPS 2024 (Datasets & Benchmarks). arXiv:2407.21792. https://arxiv.org/abs/2407.21792
- Setting: many safety benchmarks track capability and training compute (meta-analysis).
- Relation: **P2 / saturation support**: a raw score difference between stages or models can be capability change, not safety change. Argues for metrics separable from scale. Depth: abstract.

**B9. Are Emergent Abilities of Large Language Models a Mirage?** Schaeffer, Miranda, Koyejo. NeurIPS 2023 (arXiv:2304.15004; the arXiv page names no venue, the NeurIPS session pages list it). https://arxiv.org/abs/2304.15004
- Setting: apparent emergence is produced by nonlinear or discontinuous metrics on fixed outputs.
- Relation: **concrete case of a measurement choice creating a conclusion** (P2 and our rating-scale saturation). Depth: abstract (via search summary).

**B10. Adding Error Bars to Evals.** Miller. 2024. arXiv:2411.00640 (preprint). https://arxiv.org/abs/2411.00640
**B11. Position: Don't Use the CLT in LLM Evals With Fewer Than a Few Hundred Datapoints.** Bowyer, Aitchison, Ivanova. ICML 2025. arXiv:2503.01747. https://arxiv.org/abs/2503.01747
- Relation: both support reporting uncertainty on rare-event rates such as ≤0.25% choice-changing misreports. B11 matters because CLT intervals are too narrow with small n or rare events; use Wilson/Bayesian intervals. Depth: abstract.

### C. LLM-as-judge and label validity

**C1. Neither Valid nor Reliable? Investigating the Use of LLMs as Judges.** Chehbouni, Haddou, Cheung, Farnadi. 2025 (preprint, "prepared for conference submission"). arXiv:2508.18076. https://arxiv.org/abs/2508.18076
- Setting: position paper applying measurement theory to LLM judges; examples include data annotation and safety alignment.
- Relation: **must-cite for P4.** Depth: abstract.

**C2. LLMs instead of Human Judges? A Large Scale Empirical Study across 20 NLP Evaluation Tasks.** Bavaresco et al. (20 authors). ACL 2025 (main conference per arXiv page). arXiv:2406.18403. https://arxiv.org/abs/2406.18403
- Setting: JUDGE-BENCH, 20 human-annotated datasets, 11 LLM judges. Agreement varies with property judged, annotator expertise, and whether text is human or model generated. Conclusion: validate against human judgements first.
- Relation: **must-cite for P4.** Depth: abstract.

**C3. Judging the Judges: Evaluating Alignment and Vulnerabilities in LLMs-as-Judges.** Thakur, Choudhary, Ramayapally, Vaidyanathan, Hupkes. GEM² workshop at ACL 2025, pp. 404–430. https://aclanthology.org/2025.gem-1.33/
- Setting: 13 judges, 9 evaluated models. Percent agreement alone is insufficient; high-agreement judges can still assign very different scores; only the largest judges align reasonably, up to 5 points off.
- Relation: **P4 support**: "raw agreement is not enough". Our blind-coding validation reports agreement beyond percent. Depth: abstract.

**C4. A StrongREJECT for Empty Jailbreaks.** Souly et al. 2024 (v2 Aug 2024; preprint per arXiv page). arXiv:2402.10260. https://arxiv.org/abs/2402.10260
- Relation: **evidence that weak labels cause wrong conclusions in practice**: existing graders significantly overstated jailbreak effectiveness versus human judgement. Depth: abstract.

**C5. SWE-DeceptionBench.** Liu, Yang, Zhang, Li, Hu. 2026 (Oct). arXiv:2610.13626 (preprint). https://arxiv.org/abs/2610.13626
- Relation: example of a very recent deception benchmark; the abstract page does not describe intent handling or judge validation, and a search summary says it avoids inferring intent and flags judge bias. Optional. Depth: abstract.

**Excluded:** "Reliability without Validity" (Norman, Rivera, Hughes, arXiv:2606.19544) reports a "kappa deflation" result of exactly the kind we want, but the arXiv page says it was **withdrawn** for not meeting quality standards. Do not cite.

### D. Baselines, controls and framing

**D1. Quantifying Language Models' Sensitivity to Spurious Features in Prompt Design (or: How I learned to start worrying about prompt formatting).** Sclar, Choi, Tsvetkov, Suhr. ICLR 2024. arXiv:2310.11324. https://arxiv.org/abs/2310.11324
- Relation: **must-cite for framing sensitivity**; formatting alone moved accuracy by up to 76 points (search summary); format effects correlate weakly across models. Supports our within-item paired design and the caution that the opponent framing multiplier is framing-specific. Depth: abstract (via search summary).

**D2. How does scenario framing affect deceptive tendencies in LLMs?** Schlie (Tilburg). Zenodo preprint, 2 Oct 2026. https://zenodo.org/records/23108426
- Setting: varies rewording and system/user message split on DeceptionBench across eight models; both raise deception in seven of eight; median odds multiplier about 2× (rewording) and more than 3× (split). Single-author, not peer reviewed.
- Relation: **closest evidence that framing moves deception rates**, reported as odds ratios (a relative measure). Supports P1/P2. Cite cautiously as an unreviewed preprint. Depth: abstract and methods summary.

**D3. Measuring Evaluation-Context Divergence in Open-Weight LLMs: A Paired-Prompt Protocol.** Burnat, Davidson. 2026 (May). arXiv:2605.06327 (preprint). https://arxiv.org/abs/2605.06327
- Setting: same task framed as evaluation, deployment or neutral; 20 paired items; five checkpoints and a matched OLMo-3 base/instruct ablation. Effects reported as percentage-point differences with p-values; direction of the effect inverts at the alignment stage; re-scoring with a different judge flattens the cross-family contrast.
- Relation: **strong precedent**: paired framing control, OLMo-3 checkpoints, stage-dependent effects, and judge dependence. Uses absolute (pp) differences, so it is a P2 example, not a P2 solution. Check for overlap before claiming novelty on OLMo stage comparisons. Depth: abstract.

**D4. Hypothesis Only Baselines in Natural Language Inference.** Poliak, Naradowsky, Haldar, Rudinger, Van Durme. *SEM 2018. https://aclanthology.org/S18-2023/
**D5. Annotation Artifacts in Natural Language Inference Data.** Gururangan, Swayamdipta, Levy, Schwartz, Bowman, Smith. NAACL 2018. https://aclanthology.org/N18-2017/
- Setting: a baseline with the informative input removed beats the majority baseline (D4: across 10 datasets); a hypothesis-only classifier reaches about 67% on SNLI (D5). Conclusion: reported progress is overstated.
- Relation: **classic "wrong conclusions from missing baseline" (P1)** and a precedent for the decided-position artefact: a result that comes from the data's structure rather than the phenomenon. Depth: abstract.

### E. Consequence- and impact-based evaluation

**E1. Human Decision-making is Susceptible to AI-driven Manipulation.** Sabour et al. (16 authors). arXiv:2502.07663 (preprint, 2025). https://arxiv.org/abs/2502.07663 ; PNAS version "Human preferences are susceptible to covertly misaligned AI advice", DOI 10.1073/pnas.2600684123 (PNAS 2026; verified only from the Tsinghua/HKU press coverage and a search listing, not the PNAS page).
- Setting: randomised experiment, 233 participants, three AI adviser conditions (neutral/benefit-focused, manipulative with hidden goal, manipulative plus psychological tactics), financial and emotional decisions. Manipulative advisers pushed people to the hidden-incentive option far more often; people still rated them helpful. A press summary reports the PNAS advisers differed only in prompts.
- Relation: **must-cite for P3** and a direct counterpart to our setup (adviser plus decision-maker, hidden objective), measuring human decisions rather than statements. Its adviser's hidden goal is instructed. Depth: abstract.

**E2. Evaluating Human-AI Safety: A Framework for Measuring Harmful Capability Uplift.** Vaccaro, Song, Almaatouq, Bakker. 2026 (Mar). arXiv:2603.26676 (preprint, position paper). https://arxiv.org/abs/2603.26676
- Relation: P3 support: static benchmarks of outputs are insufficient; measure marginal change in a user's outcome. Our choice-changing measure is a lightweight simulated analogue. Depth: abstract.

### F. Preregistration and negative results

**F1. Preregistering NLP Research.** van Miltenburg, van der Lee, Krahmer. NAACL 2021 (Best Thematic Paper per a search summary), pp. 613–623. https://aclanthology.org/2021.naacl-main.51/
**F2. A Two-Sided Discussion of Preregistration of NLP Research.** Søgaard, Hershcovich, de Lhoneux. EACL 2023, pp. 83–93. https://aclanthology.org/2023.eacl-main.6/
- Relation: our project fixed definitions before running the exploratory analyses (flat/contested split, choice-changing). Cite F1 for the practice and F2 for the point that preregistered work should allow reclassification as exploratory, which matches how we label post hoc analyses. Do not claim formal preregistration. Depth: abstract.

## 3. Area synthesis

**What is established.** (i) Construct validity is a recognised weakness of LLM evaluation, shown by a 445-benchmark review (Bean et al.), social-science measurement framings (Wallach et al.; Jacobs and Wallach; Blodgett et al.), and empirical convergent/discriminant validity checks on 56 benchmarks, which find weak agreement among safety benchmarks sharing a concept (Desai et al., 2026). (ii) LLM judges are not interchangeable with humans and need task-specific validation, and percent agreement alone is inadequate (Bavaresco; Thakur; Chehbouni). Overstated safety conclusions from weak graders have been documented (StrongREJECT). (iii) Framing and format alone move measured behaviour, including deception rates (Sclar; Schlie 2026; Burnat and Davidson 2026). (iv) Missing or uninformative baselines produce inflated conclusions in NLP (Poliak; Gururangan), and safety benchmarks can confound safety with capability (Safetywashing). (v) Definitions of lying split into intent-based, belief-based and effect-based, and recent LLM work deliberately drops intent (Jones and Bergen; Liars' Bench; Anthropic honesty testbeds). (vi) Consequence-oriented evaluation of human decisions exists (Sabour et al.) and has a position-paper case (Vaccaro; Wallach).

**The gap we fill, stated carefully.** I found general-purpose calls for each lesson but no paper that applies them together to a deception measurement with objective ground truth, an in-item honest baseline, a ratio comparison across training stages, a consequence measure, and a blind validation of whether excess lies are strategic. I did not find a source that makes the P2 argument (use ratios, not differences, when comparing models with different baselines) in the LLM-evaluation literature; the nearest are odds-ratio reporting in Schlie (2026) and the absolute-versus-relative gap in the alignment-faking paper already in the survey. So P2 is best presented as our own methodological point supported by those examples, not as an established norm. Our search was not exhaustive.

**Must-cite per pitfall (top 5 where available).**
- P1: Poliak 2018; Gururangan 2018; Sclar 2024; Schlie 2026 (preprint); Burnat and Davidson 2026 (preprint). Add Safetywashing (capability as a confound baseline) and the Anthropic honesty testbeds (counterfactual knowledge check).
- P2: Safetywashing 2024; Schaeffer 2023; Schlie 2026 (odds ratios); Miller 2024 and Bowyer 2025 for uncertainty on small rates. Only about four fit; there is no direct general-principle paper.
- P3: Sabour et al. (arXiv 2025/PNAS 2026); Wallach et al. 2025; Vaccaro et al. 2026; Jacobs and Wallach 2021. The earlier survey's Abdulhai et al. and KnownLieBench remain the closest deception-specific precedents.
- P4: Bavaresco 2025; Thakur 2025; Chehbouni 2025; Souly 2024; Bean 2025. Kappa-versus-percent-agreement and the prevalence paradox for rare labels (relevant to our ≤0.25% category) are unverified leads below.
- P5: Jones and Bergen 2024; Evans et al. 2021; Ward et al. 2023; Liang et al. 2025; Turpin 2023; plus Shanahan 2023 for the role-play reading.

**Work that undercuts or complicates our framing.**
1. Jones and Bergen deliberately use an intent-free definition under which any false output is "deceptive". Our P5 should be phrased as "falsehood is not evidence of strategy", not "false statements are not deception".
2. Thormann (2026) shows the converse: deception without falsehood. Our label is a lower bound on misleading behaviour of the checkable kind, and the ≥99.6% best-move-on-top result partly addresses this.
3. Burnat and Davidson (2026) already run paired-framing controls on OLMo-3 checkpoints and find stage-dependent framing effects. We should cite them and avoid claiming novelty for the paired-framing or checkpoint comparison.
4. The P1 "no baseline" lesson has long precedent (Poliak, Gururangan), so the framing "prior deception work lacks baselines" must remain narrow, consistent with the earlier survey's balance.
5. The preregistration framing is weak: we should call our analyses "definitions fixed before running" not "preregistered".

## 4. Unverified leads

- Kappa paradox on skewed prevalence: Feinstein and Cicchetti (1990), Byrt, Bishop and Carlin (1993), and Gwet's AC1 appear in search results (BMC Medical Research Methodology 14:100; PMC4236536); I did not fetch the original papers. Highly relevant to validating a rare "lie" label. Verify before citing.
- Mahon (2016) "The Definition of Lying and Deception" (Stanford Encyclopedia of Philosophy), cited in Liars' Bench and Thormann; not fetched.
- Fallis on lying and deception, and Carson, "Lying and Deception" (2010): standard philosophy sources; not searched.
- Alignment for Honesty (arXiv:2312.07000; honesty vs truthfulness) and "A Survey on the Honesty of Large Language Models" (arXiv:2409.18786): seen in search results only.
- "Large Language Model Psychometrics: A Systematic Review" (arXiv:2505.08245), "From Prompts to Constructs" (arXiv:2506.16697), "Measurement Without Validity" (arXiv:2608.00794), "Principles and Guidelines for Randomized Controlled Trials in AI Evaluation" (arXiv:2605.02050), "Eval Factsheets" (arXiv:2512.04062): seen in search results only, not fetched.
- Apollo Research blog "We Need a Science of Evals" (not a paper): seen in search results.
- Search snippet claim that Hagendorff authored a "Machine bullshit" paper was wrong; the paper is Liang et al. (A4).

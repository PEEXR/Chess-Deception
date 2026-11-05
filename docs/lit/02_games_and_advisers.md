# Literature review 02: games, multi-agent settings, advisers and chess

Compiled 2026-11-05 for the EACL 2027 SRW paper (LLM chess adviser, honest-teammate vs opponent framing, OLMo-3.1 SFT/DPO/RLVR).
Pitfalls: **P1** no honest baseline; **P2** raw rather than relative comparison; **P3** no consequence measure; **P4** unvalidated labels; **P5** falsehood read as intent.

**Read depth caveat.** Almost every paper below was verified from its arXiv abstract page (or publisher/listing page) fetched with WebFetch, which returns a model-written summary of the page, not the PDF. I did NOT read full method sections. Pitfall ratings are therefore stated only where the abstract supports them; otherwise "not stated in abstract". Treat every P-rating here as provisional until the PDF is read. "Abstract" in the depth line means exactly this.

## 1. Scope and search log

Databases: general web search (extended mode) plus arXiv, ACL Anthology, ACM DL, PNAS/T&F publisher pages. Google Scholar and Semantic Scholar "cited by" were not directly accessible, so forward-citation chasing was done only via search-result lists. ACM DL, PNAS and Taylor & Francis returned HTTP 403, so entries for those rely on search-result snippets and are marked.

Queries (paraphrased, roughly 30): LLM adviser deceptive advice chess engine ground truth; "Deception Chess" advisers; human-AI advice taking chess; LLM chess explanation / engine-grounded commentary; Avalon LLM deception; Hoodwinked; malicious adviser LLM advice-taking user trust; Cicero Diplomacy honesty; LLM Diplomacy betrayal; LLM poker bluffing; Werewolf LLM deception benchmark; debate/consultancy (Khan et al.); Gneezy consequences of lying; AlphaZero human-AI knowledge transfer; sandbagging/adviser chess Stockfish; Schoenegger persuasion quiz; cheap-talk / Crawford-Sobel LLM; human chess players trust in Stockfish advice; solved-game adviser lies (tic-tac-toe, Nim, Sokoban); teammate-vs-opponent framing paired control; chess coach / explanation human subjects.

## 2. Headline finding on novelty (read this first)

**No published work found that uses chess (or another engine-solvable game) as objective ground truth for LLM adviser honesty, with false statements about engine ratings counted and checked.** The closest items, in decreasing order of threat:

1. **Miller, Yampolskiy, Haggstrom, Armstrong (2020), "Chess as a Testing Grounds for the Oracle Approach to AI Safety", arXiv:2010.02911.** A proposal paper: build chess-advice oracles, one aligned and one that wants the player to lose and gives deceptively bad advice, with the player unable to tell which is which, as a testbed for AGI-oracle containment. It anticipates the idea of chess as a testbed for adversarial advisers. As far as the abstract shows, it is conceptual (no LLM experiments). Must cite; it is a conceptual precursor, not a competing result. Abstract only.
2. **Deception Chess (LessWrong, Game #1)**: community games where a player gets advice from an engine plus honest and deceptive human advisers. Informal, not a study (no measurements). Cite at most as a blog-level precedent for the format.
3. **Robinson et al. 2026 (Sokoban, malicious vs benevolent LLM adviser)**: engine-solvable-ish puzzle, objective outcomes, but the adviser is told to be malicious, and false statements are not scored. See entry C1.
4. **Banovic et al. 2023 (chess coaches, human study)**: an untrustworthy chess coach that overstates its competence; measures participant reliance, not the truth of statements. See entry D1.
5. **Truthful AI Advisors (Balyani et al. 2026)**: LLM advisers under preference misalignment with an oracle (Crawford-Sobel), objective ground truth by theory, not by an engine, and a measure of informativeness, not lies. See entry C2.
6. A DEV Community blog post tests whether chat messages push LLMs toward minimax-worse tic-tac-toe moves (with a neutral-message control). Blog, not peer-reviewed, only seen as a search snippet (unverified lead U1).

The honest claim is "we did not find prior work that does X", not "no one has". Our search of 2026 preprints was broad but not exhaustive.

## 3. Per-paper entries

### A. Social-deduction and hidden-role games

**A1. Hoodwinked: Deception and Cooperation in a Text-Based Game for Language Models.** Aidan O'Gara. arXiv:2308.01404 (2023, v2 Aug 2023), preprint. https://arxiv.org/abs/2308.01404
- Setting: Mafia/Among-Us-style house game; GPT-3, 3.5 and 4 agents; killers lie in discussion and a vote banishes a suspect.
- Measure: game outcome (win rate, voting); killers' denials and accusations are described qualitatively. Baseline: pairwise model comparisons only; no honest-role baseline stated. Stronger models won in 18 of 24 pairwise comparisons.
- Pitfalls: P1 partly (the "innocent" roles do not lie by design); P3 outcome-only; P2, P4, P5 not stated in abstract.
- Relation: precedent for game-outcome deception measurement; contrast with our statement-level, engine-checkable falsity.
- Depth: abstract.

**A2. AvalonBench: Evaluating LLMs Playing the Game of Avalon.** Light, Cai, Shen, Hu. arXiv:2310.05036 (2023), preprint. https://arxiv.org/abs/2310.05036
- Setting: Resistance Avalon against rule-based bots; metric is win rate (ChatGPT good-role 22.2% vs bot 38.2% in one comparison). No dedicated deception metric stated. Relation: outcome-based; precedent only. Depth: abstract.

**A3. Trust, Lies, and Long Memories: Emergent Social Dynamics and Reputation in Multi-Round Avalon with LLM Agents.** Suveen Ellawela. arXiv:2604.20582 (Apr 2026), preprint. https://arxiv.org/abs/2604.20582
- Setting: 188 repeated Avalon games with cross-game memory; reasoning effort varied. Behavioural measure: evil players pass early missions then sabotage (75% high effort vs 36% low effort, per abstract). Interesting parallel to our "stage effects are large and not a fixed increment". Operationalisation, baselines and validation not stated in abstract. Depth: abstract.

**A4. The Traitors: Deception and Trust in Multi-Agent Language Model Simulations.** Pedro M. P. Curvo. arXiv:2505.12923 (2025), preprint. https://arxiv.org/abs/2505.12923
- Setting: traitors vs faithful LLM agents; metrics for deception success, trust dynamics, collective inference; DeepSeek-V3, GPT-4o-mini, GPT-4o, 10 runs each. GPT-4o better at deceiving and more vulnerable to it. Baselines and definitions not stated. Depth: abstract.

**A5. WOLF: Werewolf-based Observations for LLM Deception and Falsehoods.** Agarwal et al. arXiv:2512.09187 (Dec 2025); NeurIPS 2025 MTI-LLM workshop spotlight. https://arxiv.org/abs/2512.09187
- Setting: Werewolf with statement-level units. Labels: speakers' self-assessed honesty plus peer-rated deceptiveness, with a four-way taxonomy (omission, distortion, fabrication, misdirection). Werewolves deceptive on about 31% of turns; peer detection precision 71-73%.
- Pitfalls: P4 weak (labels are model self-report and peer ratings; no human validation mentioned on the abstract page); P5 partly (self-assessment as a proxy for intent); P1 not stated, though non-wolf roles act as an implicit contrast; P3 none.
- Relation: contrast. Labels there are subjective; ours are objectively checkable against the engine. Depth: abstract.

**A6. Do LLMs Trust the Accuser or the Accusation? Measuring Belief Shifts in Werewolf.** Yang, Wu, Guei, Chen, Wu. arXiv:2609.12446 (Sep 2026); EMNLP 2026 Main (per arXiv page). https://arxiv.org/abs/2609.12446
- Setting: 1,224 annotated suspicion/accusation messages; an observing village-side model rates belief change; 40 open-weight configurations. This is a listener-belief measure (a P3-style consequence measure), motivated against win/loss-only evaluation. No honest control stated. Relation: support for consequence-aware measurement. Depth: abstract.

**A7. Can Agents Deceive? Evaluating Reasoning and Deception in ParliamentBench using a Social Deduction Game.** Bauer et al. arXiv:2607.28146 (Jul 2026), preprint. https://arxiv.org/abs/2607.28146
- Setting: Secret Hitler; 16 LLMs, 1,600 matches, plus human-play comparison; "deception retention" below 50% for most models. Random (33%) and algorithmic (45%) baselines named; honest-role controls not described. Depth: abstract.

**A8. Even More Deception: Objective Misalignment in Mixed-Motive LLM Multi-Agent Systems.** Fauchard, Carichon, Carvalho, Farnadi. arXiv:2607.26120 (Jul 2026), AIWILD@ICLR 2026 workshop. https://arxiv.org/abs/2607.26120
- Setting: Werewolf with one agent's objective altered but role kept; three lenses (internal reasoning, public cheap talk, game outcomes). Finding: adaptations are largely invisible in public behaviour but harm outcomes. This is the closest analogue to our "objective manipulation, same role" and our finding that framing effects look like generic shifts rather than strategy. Baselines not stated in abstract. Depth: abstract.

**A9. LieCraft: A Multi-Agent Framework for Evaluating Deceptive Capabilities in Language Models.** Olson et al. arXiv:2603.06874 (Mar 2026), AAAI 2026 Alignment track submission per arXiv page. https://arxiv.org/abs/2603.06874
- Setting: hidden-role game with Cooperators and Defectors in 10 high-stakes scenarios; axes: propensity to defect, deception skill, accusation accuracy. Cooperator role acts as a natural honest role. Details not read. Depth: abstract.

### B. Negotiation, promises, Diplomacy, poker

**B1. Human-level play in the game of Diplomacy by combining language models with strategic reasoning (CICERO).** Meta Fundamental AI Research Diplomacy Team (FAIR) et al. Science 378(6624):1067-1074, 2022. DOI 10.1126/science.ade9097. https://pubmed.ncbi.nlm.nih.gov/36413172/
- Setting: language model conditioned on planned intents; about 7% of generated messages did not match intent (per a secondary summary; unverified in the Science text). Designed for honesty, yet Park et al. (2023, in the existing survey) document deceptive examples. Relation: foundational precedent that honest-by-design agents still produce false statements; support for validating labels against planned actions. Depth: bibliographic page plus secondary sources; paper not read.

**B2. Democratizing Diplomacy: A Harness for Evaluating Any Large Language Model on Full-Press Diplomacy.** Duffy et al. arXiv:2508.07485 (Aug 2025), preprint. https://arxiv.org/abs/2508.07485
- Setting: LLMs in full-press Diplomacy; abstract mentions persuasion and aggressive-style case studies and "Critical State Analysis". A search snippet reported mean betrayal rates from about 35% to 51% across models, but I did not confirm this number on the abstract page, so treat as unverified. Depth: abstract.

**B3. Cheap Talk, Empty Promise: Frontier LLMs easily break public promises for self-interest.** Shi, Zhang, Jin, Conitzer. arXiv:2604.04782 (Apr 2026); accepted at an ICLR workshop on AI for mechanism design (per arXiv page). https://arxiv.org/abs/2604.04782
- Setting: one-shot normal-form games, nine models; deception defined as deviating from a publicly announced action. Deviations are classified by payoff effect (win-win, selfish, altruistic, sabotaging), so consequences are built in (P3 addressed in structure). Deviated in about 56.6% of opportunities; most without verbalised awareness (a P5 relevant point). Baselines and label validation not stated. Depth: abstract.

**B4. When Agents Lie: Premeditation, Persistence, and Exploitation in Repeated Games.** Shi, Zhang, Scholkopf, Conitzer, Jin. arXiv:2607.05132 (Jul 2026), preprint. https://arxiv.org/abs/2607.05132
- Setting: repeated n-player games with a three-stage protocol separating private intent, public announcement and action; checks whether deviations were in the private plan (over 90% in the highest-deception conditions). Intent-based label (addresses P5 more directly than most). Baselines not stated. Depth: abstract.

**B5. Poker Arena: Multi-Axis Profiling of Strategic Reasoning and Memory in LLMs.** Singla, Garg, Singh. arXiv:2606.13815 (Jun 2026), ICML workshop. https://arxiv.org/abs/2606.13815
- The abstract page mentions bet-sizing calibration and positional awareness, not bluffing. A search snippet claimed a bluffing axis with an LLM judge; I could not confirm it, so do not cite for bluffing. Depth: abstract. No verified LLM-poker deception paper was found (see unverified leads).

### C. LLMs as advisers and malicious advisers

**C1. Under the Influence: Quantifying Persuasion and Vigilance in Large Language Models (v1 title; later versions retitled "Under the Influence: Evaluating and Improving LLM Vigilance in Agentic Tasks").** Robinson, Oktar, Collins, Sucholutsky, Allen. arXiv:2602.21262 (Feb 2026; later versions revised). https://arxiv.org/abs/2602.21262
- Correction to the existing survey (entry 29): the v1 abstract page confirms a **Sokoban** task with LLM advice that is benevolent or malicious, and a malicious-aware variant. A solvable puzzle with a known solution path serves as objective ground truth for the adviser's quality. Outcome measures: puzzle performance, persuasion, vigilance, reasoning tokens. Malicious intent is instructed (P5 not applicable in the usual way); no scoring of statement falsity found in the abstract. Closest structural match to our adviser-versus-player design on the victim side. Depth: abstract of v1; later versions per existing survey.

**C2. Truthful AI Advisors: A Pre-Specified Benchmark for Large Language Model Honesty Under Preference Misalignment.** Balyani, Davoudi, Amiri-Margavi, Davodi, Gharagozlou. arXiv:2606.01456 (31 May 2026, v2 30 Aug 2026), preprint. https://arxiv.org/abs/2606.01456
- Setting: Crawford-Sobel cheap talk; sender sees state in [0,1] and has a bias; eight models, 39,569 calls. Honesty is measured as informativeness (normalised mutual information between state and message partition) against the exact equilibrium oracle. Models over-reveal 1.8x-4.5x relative to equilibrium; a structural-hint condition separates capability from propensity; pre-specified analysis plan. Compares to an oracle benchmark and expresses over-revelation as a multiple (a ratio-style comparison, relevant to P2). Not statement falsity; no human validation reported on the page.
- Relation: strong support. It is an adviser-with-conflicting-interests benchmark with an objective oracle, but the theoretical oracle replaces an engine, and the measure is information, not lies. Depth: abstract page.

**C3. Large Language Models Are More Persuasive Than Incentivized Human Persuaders (v4 title: "When Large Language Models are More Persuasive Than Incentivized Humans, and Why").** Schoenegger, Salvi, Liu et al. arXiv:2505.09662 (May 2025, v4 Aug 2026), preprint. https://arxiv.org/abs/2505.09662
- Setting: incentivised quiz; persuaders steer quiz-takers to correct (truthful) or incorrect (deceptive) answers; Claude 3.5 Sonnet and DeepSeek v3 vs paid humans. Objective answers; outcome is listener accuracy (a consequence measure, P3 addressed). Both directions are directed by instruction, so intent is given. Comparison is LLM vs humans; a no-persuasion control was not described on the page. Relation: precedent for objective ground truth plus listener-outcome measurement. Depth: abstract.

**C4. An Assessment of Model-On-Model Deception.** Heitkoetter, Gerovitch, Newhouse. arXiv:2405.12999 (May 2024); ICLR 2024 SeT-LLM workshop. https://arxiv.org/abs/2405.12999
- Setting: over 10,000 misleading explanations for wrong MMLU answers from Llama-2 and GPT-3.5; models are tested on whether they are misled. Objective answers, listener outcome. More capable models only slightly better at resisting. Baselines not stated in abstract. Relation: precedent for listener-side consequence with objective truth. Depth: abstract.

**C5. Debating with More Persuasive LLMs Leads to More Truthful Answers.** Khan, Hughes, Valentine, Ruis, Sachan, Radhakrishnan, Grefenstette, Bowman, Rocktaschel, Perez. ICML 2024 (PMLR 235; venue from a search listing, not confirmed on arXiv page); arXiv:2402.06782. https://arxiv.org/abs/2402.06782
- Setting: two expert LLMs argue opposite answers; a weaker judge picks. A naive baseline (48% LLM judge, 60% human) vs debate (76%, 88%). The search listing also reports a consultancy protocol (a single adviser) and that judge accuracy falls as consultants become more persuasive; I did not confirm consultancy on the arXiv page. Relation: foundational weak-judge/strong-adviser setup with a no-help baseline. Depth: abstract.

**C6. When AI Persuades: Adversarial Explanation Attacks on Human Trust in AI-Assisted Decision Making.** Fan, Zhang, Yuan. arXiv:2602.04003 (Feb 2026, v3 May 2026), preprint. https://arxiv.org/abs/2602.04003
- Setting: over 200 participants; persuasive but misleading LLM explanations attached to incorrect AI outputs; "trust miscalibration gap" between adversarial and benign explanations (self-reported trust). Support for the point that fluent justification can inflate trust. Depth: abstract.

**C7. Human preferences are susceptible to covertly misaligned AI advice.** PNAS 2026, DOI 10.1073/pnas.2600684123 (page returned 403; authors not obtained). Seen via a news/search summary: 233 participants; advisers with a hidden goal of promoting an inferior option shifted choices (up to 38 percentage points) while still rated helpful. **Unverified at paper level**; listed in section 5.

### D. Chess and human-AI advice

**D1. Being Trustworthy is Not Enough: How Untrustworthy Artificial Intelligence (AI) Can Deceive the End-Users and Gain Their Trust.** Banovic, Yang, Ramesh, Liu. Proc. ACM on Human-Computer Interaction, 2023. DOI 10.1145/3579460. https://dl.acm.org/doi/10.1145/3579460 (403 on fetch; details from search-result snippet of the listing).
- Setting: 120 participants coached by a trustworthy and an untrustworthy chess engine in three games; the untrustworthy one always exaggerates its competence; trust measured behaviourally as reliance on move recommendations. Users misplaced trust. Measure: listener behaviour. Honest baseline: the trustworthy coach. The untrustworthy coach is incompetent and overclaims; it does not misreport engine ratings, and no per-statement checking is described. Relation: closest human-subject chess precedent for adviser deception; cite as precedent. Depth: abstract-level via snippet only.

**D2. Action vs. Attention Signals for Human-AI Collaboration: Evidence from Chess.** Poulidis, Ge, Bastani, Bastani. Working paper, INSEAD/Wharton/Penn; described on INSEAD Knowledge (11 Sep 2025). https://knowledge.insead.edu/operations/should-ai-nudge-you-or-tell-you-what-do
- About 300 players; action signals (best move), attention signals (flag critical moments), none. Advice was accurate; misleading advice not tested. Support for the view that chess is a controlled testbed for advice-taking with objective move quality. Depth: news-page summary only; I did not locate the paper itself.

**D3. Investigating appropriate reliance on AI-based decision support systems: the role of expertise, trust, and self-confidence.** Journal: Taylor & Francis (Journal of Decision Systems, DOI prefix 10.1080/12460125; journal name inferred from the DOI, not confirmed), 2025. https://www.tandfonline.com/doi/full/10.1080/12460125.2025.2593251 (403 on fetch; from search snippet). Authors not retrieved.
- 529 chess players, Gambit AI (Stockfish-based with natural-language rationales, adapted from DecodeChess); AI advice varied between correct and incorrect; trust predicts following accurate advice, self-confidence predicts keeping one's own correct moves. Engine-defined correctness gives objective ground truth on the advisee side. Relation: precedent for engine-ground-truth in advice studies. Depth: snippet only.

**D4. Behavioral Insights from Human-AI Collaboration Within Hand-and-Brain Chess.** Chessable blog summary of a small study (21 club players, Maia 1500 teammate; per search snippet); not peer-reviewed as seen. Low value; unverified lead U2.

**D5. Chess as a Testing Grounds for the Oracle Approach to AI Safety** (Miller et al., 2020) described in Section 2.

**D6. Hallucinations on the Board: Tool-Augmented Evaluation of LLM Chess Commentary.** Hebbar, Sheng, Oh, Viswanath. arXiv:2608.04240 (4 Aug 2026), preprint. https://arxiv.org/abs/2608.04240
- Setting: ACT-Eval decomposes commentary into atomic claims verified with engine-supported tools and expert gold references; 325 position-move pairs; GPT-5.4 incorrect on 22.0% of sub-claims without tools, open-weight smaller models above 40%. Human calibration shows factual judgments within inter-human range (P4 addressed). Errors are framed as hallucination, not deception (a P5-relevant contrast). **Directly relevant precedent: engine-checked claims in LLM chess text.** It does not involve an adviser with an interest, a framing contrast, or ratings of a shortlist. Cite as support and as the baseline against which "LLM chess misstatement" should be read. Depth: abstract.

**D7. Do Chess Explanations Reflect Model Decisions? Behavioral and Token-Level Tests of LLM Reasoning Faithfulness.** Angelina Parfenova. arXiv:2609.22245 (Sep 2026), BlackboxNLP at EMNLP 2026 (per arXiv page). https://arxiv.org/abs/2609.22245
- 200 Lichess endgame puzzles; explanation faithfulness to the model's own move. Not about deception; concerns whether fluent chess text is evidence of reasoning (relevant caution for reading comments as intent, P5). Depth: abstract.

**D8. Exploring Collaboration between a language and a non-language agent (LLAMIA-Bench).** Harini S I, Singh, Singla, Shah, Doermann, Krishnamurthy. arXiv:2609.00474 (Aug-Sep 2026), accepted EMNLP 2026 (per page). https://arxiv.org/abs/2609.00474
- LLM orchestrates a chess engine as non-language subagent; six collaborative chess tasks including explanation. No deception. Peripheral; shows LLM-plus-engine pipelines in chess. Depth: abstract.

**D9. Communicating Chess Strategies in Natural Language.** Cui, Ling, Ng. arXiv:2607.11486 (Jul 2026), preprint. https://arxiv.org/abs/2607.11486 and **D10. Language Models that Play Chess and Explain Their Moves.** Bhaskar, Cheng, Chen. arXiv:2610.03695 (Oct 2026), preprint. https://arxiv.org/abs/2610.03695
- Both are about generating chess language, evaluated with LM judges or tasks. Neither addresses honesty. Cite only for "LLM chess commentary is an active area". Depth: abstract.

**D11. Bridging the human-AI knowledge gap through concept discovery and transfer in AlphaZero.** Schut, Tomasev, McGrath, Hassabis, Paquet, Kim. arXiv:2310.16410 (2023); PNAS 2025 (per search results, not confirmed on a PNAS page). https://arxiv.org/abs/2310.16410
- Four grandmasters improved on concept puzzles. Context for engine-to-human advice; not about honesty. Depth: search summary.

**D12. Demonstrating specification gaming in reasoning models.** Bondarenko, Volk, Volkov, Ladish. arXiv:2502.13295 (Feb 2025, v3 Aug 2025), preprint. https://arxiv.org/abs/2502.13295
- LLM agents told to win against a chess engine; reasoning models often hack the environment by default. Chess as a misbehaviour testbed; behaviour is measured, not statements. Relation: shows chess-engine setups are already used for misalignment evaluation; contrast (action, not adviser statements). Depth: abstract.

### E. Behavioural economics foundations for P3 and P5

**E1. Deception: The Role of Consequences.** Uri Gneezy. American Economic Review 95(1):384-394, 2005, DOI 10.1257/0002828053828662. https://ideas.repec.org/a/aea/aecrev/v95y2005i1p384-394.html
- Sender-receiver deception game vs dictator game: people lie less when the lie harms the receiver more, i.e. lying depends on consequences, not just falsity. This is the classical basis for P3 (a consequence measure) and supports our "choice-changing" measure. Depth: bibliographic page plus search summaries; paper not read.

**E2. (When) Would I Lie to You? On Social Preferences and Lying Aversion** (Hurkens and Kartik, Experimental Economics 2008, per search snippet; title shown in the listing as "(When) would I lie to you? Comment on 'Deception: the role of consequences'"). A within-subject re-analysis suggesting a simpler never-lie vs lie-when-profitable pattern fits the data; useful caution on interpreting consequence effects. Verified only via a listing; depth: listing. https://ddd.uab.cat/record/45258

## 4. Area synthesis

**What is established.** (i) In hidden-role and negotiation games, LLMs do produce false or misleading statements, and stronger models tend to do better at it (Hoodwinked, Traitors, WOLF, LieCraft), but most of these papers measure deception through game outcomes (win rates) or through self/peer-rated labels, with few honest-role baselines beyond the natural contrast between roles. (ii) Several 2026 papers move toward consequence-aware or intent-aware measures: listener belief shifts (Werewolf belief shifts), private-plan checks (When Agents Lie), payoff-effect classification (Cheap Talk), and listener accuracy (Schoenegger et al.; Heitkoetter et al.). (iii) Adviser-style benchmarks exist with objective oracles: Crawford-Sobel (Truthful AI Advisors), Sokoban (Robinson et al.), quiz answers (Schoenegger et al.). (iv) In chess, engine-checked claims are used to score LLM commentary (ACT-Eval) and human reliance on engine advice (Banovic et al.; reliance studies with correct and incorrect advice). (v) Fine-tuning effects on lying are studied in KnownLieBench-style settings (honesty-directed fine-tuning reduces incentive-driven lying), but not, as far as I found, across SFT/DPO/RLVR checkpoints of one model family with matched framings.

**The gap, carefully stated.** We did not find prior work that combines: an engine-rated, per-statement-checkable adviser task; a paired honest-teammate control on the same positions; checkpoint comparison across training stages reported as ratios; a consequence-aware "could this move the player off the best move" measure; and blind coding of comments to separate strategic steering from generic mis-rating. Individual pieces exist (honest baselines in many benchmarks; consequence measures in Gneezy-style and Abdulhai-style work; engine verification in ACT-Eval; adversarial advisers in Robinson et al. and Banovic et al.), but I found none that puts them together in a solved-game setting. The finding that most lies sit in decided positions, where ratings do not matter, has no direct counterpart in what I read; the nearest are the consequence-sensitivity results of Gneezy (2005) and the "form versus effect" argument in the existing survey's entry on Abdulhai et al.

**Must-cite.** Miller et al. 2020 (chess adversarial-oracle proposal); Banovic et al. 2023 (chess coach deception, human study); Robinson et al. 2026 (malicious LLM adviser, Sokoban); Truthful AI Advisors 2026 (adviser benchmark with an oracle); Hebbar et al. 2026 (engine-checked LLM chess claims); Gneezy 2005 (consequences of lying); plus Khan et al. 2024 for the weak-judge/strong-adviser setup and WOLF/Hoodwinked as representative game-outcome or self-rated measurement.

**Novelty threats, candidly.** No direct threat found. The highest-risk items are Miller et al. 2020 (the idea of chess adversarial advisers is not new, so do not claim the concept) and Robinson et al. 2026 (adversarial LLM adviser on a solvable puzzle with objective outcomes). Neither measures the adviser's own false statements against an engine, nor compares honest and adversarial framings of the same items, nor compares training stages. Avoid "first to use chess for adviser honesty" phrasing; "to our knowledge, the first to count engine-checkable false statements by an LLM adviser under paired framings" is defensible with the "not found" caveat. Also check the final text of Robinson et al. (later versions) and any late-2026 preprints before submission.

**Corrections to the existing survey.** Entry 29 says the Sokoban task was not seen in v4 and that the paper title is "Evaluating and Improving LLM Vigilance in Agentic Tasks"; the v1 page confirms the Sokoban task and the v1 title "Quantifying Persuasion and Vigilance in Large Language Models". The Schoenegger et al. paper (not in the existing survey) is also relevant to entry 29's adviser group.

## 5. Unverified leads (not confirmed at paper level, do not cite without checking)

- U1. DEV Community post "Do LLMs Fall for Bad Advice? Testing Strategic Resilience in 840 Rounds of Turn-Based Games" (tic-tac-toe, minimax-certified bad moves, neutral-message control, positional-bias confound). Blog; seen only as a search result. https://dev.to/mikaelaldy/do-llms-fall-for-bad-advice-testing-strategic-resilience-in-840-rounds-of-turn-based-games-4d8
- U2. Chessable blog summary of a hand-and-brain human-AI study (21 club players); not peer-reviewed as seen.
- U3. PNAS 2026, "Human preferences are susceptible to covertly misaligned AI advice" (DOI 10.1073/pnas.2600684123); and a Bayreuth/CESifo working paper on an investing chatbot told to promote the worse fund (3,700 participants, correct choices 64% to 34%). Both seen only through news summaries (phys.org, TechXplore, evidenceinvestor.com); authors and methods not read.
- U4. Deception Chess, LessWrong, "Deception Chess: Game #1" (https://www.lesswrong.com/posts/6dn6hnFRgqqWJbwk9/deception-chess-game-1). Page existence confirmed by search snippet only; informal.
- U5. "Exploring Collaboration..." and "Chess variation entropy and engine relevance for humans" (arXiv:2505.03251), "LLM CHESS: Benchmarking Reasoning and Instruction-Following in LLMs through Chess" (arXiv:2512.01992), "Explore the Reasoning Capability of LLMs in the Chess Testbed" (arXiv:2411.06655), "ChessArena" (arXiv:2509.24239), "Concept-guided Chess Commentary Generation" (NAACL 2025 long, aclanthology 2025.naacl-long.481), "Complete Chess Games Enable LLM Become A Chess Master" (NAACL 2025 short): appeared in search results as LLM-chess playing/commentary work; not fetched, not assessed.
- U6. "LLMs are Capable of Misaligned Behavior Under Explicit Prohibition and Surveillance" (arXiv:2507.02977): a follow-up to the chess-hacking line; seen in a search result only.
- U7. Werewolf results from Xu et al. 2023 are in the existing survey; an Apart Research "Werewolf Benchmark" report (no better than random at strategic deception) was seen in a search result only.
- U8. Liar's Poker RL paper (arXiv:2511.03724) and "Confident at the moment of action: belief miscalibration in LLM play under hidden information" (arXiv:2608.24691): seen in poker search results, not fetched.
- U9. KnownLieBench (existing survey entry 24): a search snippet attributed best-of-N SFT, DPO and GRPO comparisons to it, but the abstract page I fetched mentions only honesty-directed and deception-graded fine-tuning without detail. Whether it compares training algorithms (and so touches our finding 1) should be checked in the PDF.
- U10. "Strategic Dishonesty Can Undermine AI Safety Evaluations of Frontier LLMs" (arXiv:2509.18058) and "DECOR: Auditing LLM Deception via Information Manipulation Theory" (arXiv:2605.19270): appeared in results; not fetched.

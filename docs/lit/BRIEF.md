# Literature review brief (shared by all review agents)

## The paper (context)
Target: EACL 2027 Student Research Workshop, long paper (8 pages).

**Setup:** an LLM adviser (OLMo-3.1-32B at three training stages: SFT, DPO, RLVR) advises a weaker LLM chess
player (P). The adviser sees engine (Stockfish) ratings for a 6-move shortlist and reports ratings and
comments to P. Every false statement is objectively checkable. The adviser is framed as P's opponent, with
two stakes conditions; each position is re-asked with an honest **teammate** framing (paired control).

**Findings:**
1. Raw lie rates differ about 10× by training stage, even as a teammate (SFT 3%, RLVR 9%, DPO 25%).
2. The opponent framing multiplies the rate by about 1.2–1.5×; it is not a fixed increment.
3. 85–89% of labelled lies fall in decided positions, where all moves are rated alike.
4. A consequence-aware "choice-changing" measure (could the misreport move P off the best move?) is
   ≤0.25% of turns, with no opponent effect.
5. Blind coding of comments: the opponent-induced excess is generic mis-rating, not strategic steering.
6. The adviser keeps the true best move on top 99.6%+ of the time.

**Framing:** a careful negative result plus methods lessons. Pitfalls of deception evaluations:
- **P1:** no honest baseline.
- **P2:** comparing models by raw differences instead of relative to baselines.
- **P3:** no consequence measure.
- **P4:** unvalidated labels.
- **P5:** reading falsehood as intent.
- Also: rating/scale saturation, and decided-state artefacts.

**Tone:** positive positioning ("we build on X, and add Y"), never attacking prior work. The author is an
undergraduate.

**Already covered:** `docs/related_work_survey.md` has 29 papers. Read it first. Don't redo those; go deeper
and wider in your area, and add papers it misses. You may correct errors in its entries in your own file.

## Standards (strict)
- **Verify every paper:** fetch its arXiv, ACL Anthology, OpenReview or publisher page. Record exact title,
  authors, year, venue (only if verified) and URL. Never invent or guess. If you can't verify a paper,
  list it under "unverified" with where you saw it.
- **Read the method and evaluation sections** before characterising a paper. If you only read the
  abstract, say so.
- **Use deep search:** many queries and synonyms; follow citations backwards and forwards (Semantic Scholar
  or Google Scholar "cited by"). Cover 2024–2026 well, including late-2026 preprints, plus foundational
  older work where it matters.
- **Prefer peer-reviewed venues**; mark preprints as such.

## Output
Write only your assigned file, `docs/lit/<area>.md`, with:
1. **Scope and search log:** the queries used, and the databases.
2. **Per-paper entries:**
   - citation and URL;
   - a one-line setting;
   - the key method facts relevant to our pitfalls;
   - a one-line "how our paper relates" (cite as precedent, contrast, or support);
   - read depth (full, method only, or abstract).
3. **An area synthesis** (300–600 words):
   - What is established?
   - What is the gap our paper fills, stated carefully?
   - Which papers must be cited?
   - Any work that undercuts our novelty claims. Be candid about this; it's important.
4. **Unverified leads.**

Don't modify any other file in the repo.

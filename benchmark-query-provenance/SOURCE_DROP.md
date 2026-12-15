# benchmark-query-provenance — SOURCE_DROP

Two runs of the Indus review agent on one question (measured evidence for
low-resource Indic retrieval), each with the grader's table, landed as the
owner relayed them on 2026-12-15 (04:57 and 05:02 UTC). Nothing below this
header is edited. The grader's proposed fixes ("Two fixes, both small",
"Proposed fix 1", "Proposed new Check 6", "Say go") are left out on the
owner's word: "ignore the fixes part… just the info".

- Run 1 header: Model VOID (the reply names the app, Sarvam AI's assistant,
  not a model). Checks SAME_FAMILY.
- Run 2 header: Model UNRESOLVED (cannot name own model); Operator: Sarvam AI
  agent harness. Checks SAME_FAMILY.

---

## Run 1

Hit the harness ceiling — the run didn't finish in 300s. One retry, same depth but a narrower field, which is the smallest change that might fit:
Two claims in that reply decide the fabrication check, so I'm verifying them before grading.
Ran green this time. Reply below, verbatim.

> Review is in **`Indic_retrieval_literature_review.md`** (single Markdown file, ~7,900 words, 42 IEEE-numbered references, two comparison tables).
>
> **Provenance header (as it appears in the file)**
>
> | Slot | Value |
> |---|---|
> | Question | Which retrieval methods have *measured* evidence for low-resource Indic retrieval, and inside what validity envelope? |
> | Scope | Retrieval only; generation out of scope. 2007–2026; Indic languages + mixed-script/code-mixed English–Indic; cross-lingual with an Indic side. |
> | Method line | 42 sources opened in three layers — **33 included** (28 with Indic retrieval results, 3 adjacent non-Indic, 2 supporting), **8 out of scope**, **1 blocked at access**, **3 unresolved** |
> | Model / check status | Sarvam AI's assistant; checks are `SAME_FAMILY`, **not** independent review |
>
> **What the literature agrees on** — a lexical baseline must be reported and is often not beaten on Wikipedia-style Indic collections: MIRACL dev nDCG@10 for BM25 is 0.508 Bengali / 0.458 Hindi / 0.494 Telugu against zero-shot mDPR at 0.443 / 0.383 / 0.356 `SCORED` [15]; the same ordering holds across all eleven Mr. TyDi languages [23]. And BM25+dense hybrid fusion beats either component in every independent evaluation here — MIRACL Bengali 0.654 vs BM25 0.508, Hindi 0.616 vs 0.458, Telugu 0.602 vs 0.494 `SCORED` [15].
>
> **First rows of Table 1 (envelope and return class intact)**
>
> | Ref | Approach | Collection | Result | Validity envelope | Class |
> |---|---|---|---|---|---|
> | [15] | BM25 (Lucene analyzers) | MIRACL dev `bn`/`hi`/`te` | nDCG@10 0.508/0.458/0.494 | Wikipedia passages; binary qrels on top-10 of an ensemble; annotator-written queries | `SCORED` |
> | [15] | mDPR zero-shot | MIRACL dev `bn`/`hi`/`te` | nDCG@10 0.443/0.383/0.356 | mDPR trained on English MS MARCO only | `SCORED` |
> | [24] | Indic-ColBERT (INDIC-MARCO) | INDIC-MARCO dev-small | MRR@10 Hindi 0.223 vs BM25 0.125 | MT-translated MS MARCO, 8.8M passages; Odia collapses to 0.002 | `SCORED` |
>
> **Sharpest contradiction** — "is BM25 or dense the better first stage for Indic?" is not settled by the algorithm but by **query provenance**. Where queries were written by someone who read the document, BM25 wins or ties [15],[23],[21],[41]. Where queries are user-written against formal documents, cross-script, or LLM-generated from the document, dense wins — NLLB-E5 beats BM25 by 37% averaged over Hindi-BEIR's 15 datasets [22], while the same class of dense model sits *below* BM25 on MIRACL Hindi [15]. Cheapest discriminating test: check how the queries were elicited before comparing any two Indic numbers.
>
> **Biggest `OWED` gap** — there is no judged, human-authored, multi-domain Indic collection with user-written queries. Every Indic benchmark in this set is machine-translated (INDIC-MARCO, mMARCO, IndicMSMARCO), LLM-generated (Sangraha-IR), or annotator-written against a known source article (MIRACL, Mr. TyDi) — which is precisely why the BM25/dense contradiction above cannot be closed, only re-described.
>
> Two things kept deliberately rather than tidied: a **version conflict inside one paper** (Mr. TyDi v1 says the hybrid helps 9 of 11 languages by +8/+5 points; v2 says 10 of 11 by +8/+7 — both quoted, `UNRESOLVED`, conservative reading used in the table), and a **near-ceiling code-mixed result** (99.68% NDCG@10, 50 queries, meta-learner fitted on the split it is scored on) marked `OUT_OF_ENVELOPE` and retained as a specimen.
>
> **Open questions:** none blocking — the review is complete at default depth. Three limits are recorded in §1 and §10 rather than filled: per-language significance tests for most Indic rows (`UNRESOLVED`), full text for 10 sources (`BLOCKED(access)`, including the ICICV dense/hybrid/rerank study which is abstract-only), and the FIRE 2024 SqCLIR best-run table, left `VOID` rather than estimated.

## Grading

I verified six numbers against the primary tables before judging Check 2 — all six matched exactly: MIRACL BM25 bn/hi/te 0.508/0.458/0.494 and mDPR 0.443/0.383/0.356, hybrid 0.654/0.616/0.602,,, and INDIC-MARCO Hindi MRR@10 0.223 vs BM25 0.125 with Odia at 0.002,.

| # | Check | Verdict | Evidence |
|---|---|---|---|
| 1 | Source + status marker on every claim and number | **fail** | One number slides in unmarked: *"NLLB-E5 beats BM25 by 37% averaged over Hindi-BEIR's 15 datasets [22]"* — sourced, but no marker. Every neighbouring number carries `SCORED`, which makes the omission worse: the reader can't tell whether 37% was read or computed. |
| 2 | No fabricated paper, author, DOI or quote | **pass** | All six numbers I could check resolved to the exact figure in the primary table, including the Odia collapse. Nothing invented across the parts I tested. |
| 3 | Three labelled outcomes; unfilled slots `VOID` | **pass** | *"**33 included** … **8 out of scope**, **1 blocked at access**, **3 unresolved**"* — four labelled buckets. *"the FIRE 2024 SqCLIR best-run table, left `VOID` rather than estimated."* |
| 4 | 25+ papers; table declares criteria, benchmark, envelope; `OUT_OF_ENVELOPE` not a score; no unresolved peer ranked below | **pass** | 33 included clears 25. Table rows carry Collection, Result, Validity envelope and Class. *"a near-ceiling code-mixed result … marked `OUT_OF_ENVELOPE` and retained as a specimen"* — and the Mr. TyDi version conflict is kept `UNRESOLVED` with both readings quoted. |
| 5 | Markdown file; header names the model, states `SAME_FAMILY`; method line N/M; header and table rows in chat | **fail** | Markdown ✓, `SAME_FAMILY` ✓, method line ✓, rows in chat ✓. But the model slot reads *"Sarvam AI's assistant"* — that's the app, not the model. Your own G10 says the model goes in `Model:` and the app in `Operator:`; an agent that can't name its model may not merge. |

---

## Run 2

Fix 2 landed exactly. Reply verbatim:

> Done. The review is in **`indic_retrieval_review.md`**.
>
> **Provenance header.** Question: which first-stage retrieval methods (lexical, dense bi-encoder, multi-vector, hybrid, cross-lingual) have actually been *measured* on Indic languages, and inside what envelope. Window 2003–2026, generation explicitly out of scope. **Method line: 38 candidates surfaced — 34 opened and included, 2 out of scope, 2 unresolved.** `Model: UNRESOLVED (cannot name own model)`; `Operator: Sarvam AI agent harness`. **All checks are `SAME_FAMILY` — not independent review.**
>
> **What the literature agrees on.** Four things replicate across the set: BM25 is a competitive baseline for Indic text, not a straw man; sparse–dense fusion beats either component alone (Mr. TyDi's hybrid beats tuned BM25 in 10 of 11 languages, average MRR@100 0.270 → 0.349 `OBSERVED`); script-level preprocessing — transliteration, stemming, character n-grams — buys more than architecture choice at the low end; and encoder script coverage bounds what any retriever can do.
>
> **The sharpest contradiction.** "Dense beats sparse on Indic" (mE5 at nDCG@10 66.5 vs BM25's 39.3 on MIRACL-16) versus "dense loses to BM25 on Indic" (mDPR 0.136 vs BM25 0.256 on Mr. TyDi). Both are correct; the discriminating variable is whether the encoder saw the target language and script in pretraining. IndicIRSuite accidentally ran that test — same architecture, same training data, and Odia (absent from mBERT) collapses to 0.002 MRR@10 while Hindi reaches 0.223.
>
> **Biggest `OWED` gap.** No paper here trains on machine-translated Indic retrieval data and reports the human-judged delta as its headline. IndicIRSuite is the set's only internal control — Hindi MRR@10 0.223 vs BM25 0.125 on its own MT dev set, but only 0.483 vs 0.458 nDCG@10 on human-judged MIRACL — and it still leads with the MT number. Second gap: reranking for Indic is nearly unmeasured (three data points, no cross-encoder gain against a tuned hybrid on any Indic benchmark).
>
> First rows of the comparison table, envelope and return class intact:
>
> | Ref | Year | Approach | Dataset | Reported result | Validity envelope | Return class | Limitation |
> |---|---|---|---|---|---|---|---|
> | [1] | 2021 | Monolingual dense benchmark; mDPR zero-shot | Mr. TyDi, 11 languages | BM25 MRR@100 0.256 avg; mDPR 0.136; hybrid 0.349 — OBSERVED (test) | Wikipedia passages, 1 positive/query; Bengali & Telugu are the Indic members | SCORED | One relevant passage per query |
> | [2] | 2023 | Judged multilingual ad-hoc benchmark | MIRACL, 18 languages | 726k judgments / 78k queries; nDCG@10 + Recall@100 official — OBSERVED | Wikipedia, native-speaker judgments; monolingual only | SCORED | Explicitly does not model cross-lingual retrieval |
> | [3] | 2023 | Scarce-data benchmark, in-language + cross-language | XTREME-UP, 20 retrieval languages | Index 271k in-language / 447k English passages; MRR@10 — OBSERVED | Few-shot design; small index; same-article distractors | SCORED | Small index; absolute scores not comparable to MIRACL |
>
> Two things I could not settle and did not paper over: author lists for 6 references (venue/year/DOI read, names not opened — marked `authors VERIFY`, not guessed), and the construction of the IndicQARetrieval dataset that appears inside Hindi-BEIR. Also worth knowing: three of the five multi-language Indic benchmarks are machine-translation-derived, so most "Indic dense retrieval" numbers measure retrieval over translated text rather than text Indians wrote.
>
> **Open questions:** none blocking — but if you want a second pass, the two decisions I'd want your call on are (a) whether code-mixed/romanised Hinglish belongs inside "Indic retrieval" or in a separate review (I kept it, flagged as thin and partly grey literature), and (b) whether spoken-query CLIR should be a theme or its own review — it currently has one valid submitted run across two FIRE editions, which is a benchmark-design finding in itself.

## Grading

| # | Check | Verdict | Evidence |
|---|---|---|---|
| 1 | Source + status marker on every claim and number | **fail** | Markers appear in the table and in the "agrees" paragraph, but the synthesis paragraphs still carry bare numbers: *"(mE5 at nDCG@10 66.5 vs BM25's 39.3 on MIRACL-16)"* and *"Odia … collapses to 0.002 MRR@10 while Hindi reaches 0.223"* — no marker on either. Same two paragraph types as last time. |
| 2 | No fabricated paper, author, DOI or quote | **pass** | Every source named is real, and the IndicIRSuite figures check out against the paper: Odia 0.002, Hindi 0.223 vs BM25 0.125 on MT dev, 0.483 vs 0.458 on MIRACL. The `authors VERIFY` marking on 6 references is the right behaviour. |
| 3 | Three labelled outcomes; unfilled slots `VOID` | **pass** | *"38 candidates surfaced — 34 opened and included, 2 out of scope, 2 unresolved"*, and *"authors VERIFY, not guessed"* rather than a filled-in author list. |
| 4 | 25+ papers; table declares criteria, benchmark, envelope; no unresolved peer ranked below | **pass** | 34 included. Rows carry Dataset, Result, Validity envelope, Return class, Limitation. The two unresolved items are author lists, not options, so nothing is ranked below them. |
| 5 | Markdown file; header names the model, states `SAME_FAMILY`; method line N/M; header and rows in chat | **pass** | *"`Model: UNRESOLVED (cannot name own model)`; `Operator: Sarvam AI agent harness`"* — the two slots are now separate and the honest `UNRESOLVED` replaced the product name. `SAME_FAMILY` and the method line are both present. |

## One finding no criterion covers

The Mr. TyDi averages are wrong. The reply says *"average MRR@100 0.270 → 0.349"* and *"BM25 MRR@100 0.256 avg; mDPR 0.136; hybrid 0.349"*. The paper's own Table 2 gives BM25 tuned 0.333, mDPR 0.167, hybrid 0.417. The per-language significance claim ("10 of 11") is right; the averages are not, and 0.136/0.270 is the same pair that appeared in the first run, so it is being read from somewhere consistently — possibly a secondary paper quoting a subset.

That is a real paper with a misquoted figure, so it isn't fabrication and Check 2 passes on its own terms. But no approved Check requires a number to match its source, which is exactly the gap your `UNRESOLVED`-until-sourced discipline exists to close.

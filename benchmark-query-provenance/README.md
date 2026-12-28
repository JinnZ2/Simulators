# benchmark-query-provenance

A study-method rule and the numbers behind it, from two runs of the Indus
review agent on low-resource Indic retrieval (`SOURCE_DROP.md`). Filed as
information. The rule is **PROPOSED**, not adopted.

## Rule (PROPOSED)

**Before comparing two benchmark numbers, check how each benchmark's queries
were elicited:**

| elicitation | example in the drop |
|---|---|
| read-the-document (annotator wrote the query after reading the passage) | MIRACL, Mr. TyDi |
| real users (query written without the target document in hand) | none Indic and multi-domain (`BQP_013`, OWED) |
| translated (MT of a non-Indic collection) | INDIC-MARCO, mMARCO, IndicMSMARCO |
| generated (LLM wrote the query from the document) | Sangraha-IR |

Two numbers from different rows of this table are not one comparison.

- **Source**: Indus review agent, run 1, "Sharpest contradiction" ("not
  settled by the algorithm but by query provenance … check how the queries
  were elicited before comparing any two Indic numbers"). SAME_FAMILY, Model
  VOID.
- **Competing explanation, kept beside it**: run 2 explains the same
  BM25-vs-dense split by whether the encoder saw the language and script in
  pretraining (`BQP_011`). Both runs cite the Odia 0.002 collapse. Both can
  act at once. UNRESOLVED (`BQP_010`, `BQP_011`).
- **Parallel**: the rendering audit asks how a number was produced before
  reading it; this asks how a benchmark's queries were produced before
  comparing it. Same shape, one layer up. The audit's file is not in this
  repo, so it is named, not linked.

## Found while filing

The Mr. TyDi averages disagree between run 2 (BM25 0.256, mDPR 0.136,
hybrid 0.349, "0.270 → 0.349") and the grader (Table 2: BM25 tuned 0.333,
mDPR 0.167, hybrid 0.417). Both match a real Table 2, **of different arXiv
versions** of 2108.08787: v1 (19 Aug 2021) carries the run's figures, v2
(8 Nov 2021, Mr. TyDi v1.1 data) carries the grader's. The same split
reverses run 1's version labels: v1 says ten of eleven languages, +8/+7;
v2 says nine of eleven, +8/+5. `BQP_008`, `BQP_009`. Read through a
fetch summary of each PDF, not a hand read of the table.

## Files

- `SOURCE_DROP.md` — both runs and both grading tables, verbatim, fixes
  sections left out on the owner's word.
- `CLAIM_TABLE.md` — `BQP_001..BQP_016`, every row SAME_FAMILY.

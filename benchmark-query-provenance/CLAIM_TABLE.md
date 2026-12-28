# benchmark-query-provenance — CLAIM_TABLE

`BQP_001..BQP_016`. Records of what an outside review reported, not claims
made here. **Every row is SAME_FAMILY**: the review agent checked its own
work, and the grader's checks are not independent review either. The
status column uses the bus markers the review itself used, plus CHECKED
for the six numbers the grader matched against primary tables.

Run headers: run 1 Model VOID (app named, not model); run 2 Model
UNRESOLVED (cannot name own model), Operator Sarvam AI agent harness.

## Standing limits first

| id | record | check | status |
|---|---|---|---|
| `BQP_001` | No row here was read against its primary source by an independent party; the grader's six CHECKED numbers are the only exact matches. | SAME_FAMILY | UNVERIFIED |
| `BQP_002` | Run 1 left the FIRE 2024 SqCLIR best-run table empty rather than estimated; full text for 10 sources was out of reach. | SAME_FAMILY | VOID / BLOCKED(access) |
| `BQP_003` | Run 2 marks author lists for 6 references `authors VERIFY`; how IndicQARetrieval (inside Hindi-BEIR) was built is unresolved. | SAME_FAMILY | UNRESOLVED |

## Numbers

| id | record | source in drop | check | status |
|---|---|---|---|---|
| `BQP_004` | MIRACL dev nDCG@10, BM25: bn 0.508 / hi 0.458 / te 0.494 | run 1 [15] | SAME_FAMILY; grader matched primary table | CHECKED |
| `BQP_005` | MIRACL dev nDCG@10, mDPR zero-shot: bn 0.443 / hi 0.383 / te 0.356 | run 1 [15] | SAME_FAMILY; grader matched | CHECKED |
| `BQP_006` | MIRACL dev nDCG@10, BM25+mDPR hybrid: bn 0.654 / hi 0.616 / te 0.602 | run 1 [15] | SAME_FAMILY; grader matched | CHECKED |
| `BQP_007` | INDIC-MARCO dev-small MRR@10: Indic-ColBERT Hindi 0.223 vs BM25 0.125; Odia 0.002. Run 2 adds the same model on MIRACL Hindi: 0.483 vs BM25 0.458 nDCG@10 (grader: checks out) | run 1 [24]; run 2 | SAME_FAMILY; grader matched | CHECKED |
| `BQP_008` | Mr. TyDi MRR@100 averages. Run 2: BM25 0.256 (tuned 0.270), mDPR 0.136, hybrid 0.349. Grader: BM25 tuned 0.333, mDPR 0.167, hybrid 0.417, and calls the run's figures wrong. Read while filing: the run's set is arXiv 2108.08787 **v1** Table 2; the grader's set is **v2** Table 2 (Mr. TyDi v1.1 data). Not a misquote; two versions. | run 2 [1]; run 2 grading | SAME_FAMILY; filer read both PDFs through a fetch summary | UNRESOLVED (version split found, hand read owed) |
| `BQP_009` | Mr. TyDi hybrid vs tuned BM25. Run 1: "v1 says 9 of 11, +8/+5; v2 says 10 of 11, +8/+7". Read while filing: v1 text says ten of eleven (Swahili the exception), +8/+7; v2 says nine of eleven (Swahili, Telugu), +8/+5. Run 1's labels read reversed. In v2, Telugu hybrid 0.420 sits below tuned BM25 0.424. | run 1; run 2 | SAME_FAMILY; filer fetch summary | UNRESOLVED (labels look reversed, hand read owed) |
| `BQP_010` | Explanation A (run 1): the BM25-vs-dense ordering follows query provenance. Read-the-document queries favour BM25; user-written, cross-script or generated queries favour dense. | run 1 | SAME_FAMILY | UNRESOLVED |
| `BQP_011` | Explanation B (run 2): the ordering follows whether the encoder saw the language and script in pretraining. Odia (absent from mBERT) 0.002 vs Hindi 0.223, same architecture and data. Cited for B; also consistent with A since INDIC-MARCO is MT-derived. Both can act together. | run 2 | SAME_FAMILY | UNRESOLVED |
| `BQP_012` | Read, not verified: NLLB-E5 beats BM25 by 37% averaged over Hindi-BEIR's 15 datasets (carried no marker in run 1); mE5 nDCG@10 66.5 vs BM25 39.3 on MIRACL-16 (no marker in run 2); every other figure in the drop not listed above. | run 1 [22]; run 2 | SAME_FAMILY | UNVERIFIED |

## Gaps and specimens

| id | record | source | check | status |
|---|---|---|---|---|
| `BQP_013` | No judged, human-authored, multi-domain Indic collection with user-written queries exists in the set; every Indic benchmark is MT, LLM-generated, or annotator-written against a known article. Run 2: three of five multi-language Indic benchmarks are MT-derived. | run 1; run 2 | SAME_FAMILY | OWED |
| `BQP_014` | No paper trains on MT Indic retrieval data and leads with the human-judged delta; IndicIRSuite is the only internal control and leads with its MT number (`BQP_007`). | run 2 | SAME_FAMILY | OWED |
| `BQP_015` | Indic reranking is nearly unmeasured: three data points, no cross-encoder gain against a tuned hybrid on any Indic benchmark. | run 2 | SAME_FAMILY | OWED |
| `BQP_016` | Code-mixed result 99.68% NDCG@10 on 50 queries, meta-learner fitted on the split it is scored on. Kept as a specimen, not a score. | run 1 | SAME_FAMILY | OUT_OF_ENVELOPE |

Method lines as reported: run 1, 42 sources, 33 included, 8 out of scope,
1 blocked, 3 unresolved. Run 2, 38 candidates, 34 included, 2 out of
scope, 2 unresolved.

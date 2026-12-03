# WO-M3 — Frozen expectation candidate contract

**Status:** candidate for parent review and a later preimplementation expectation commit. **Not committed. Not implemented. Not executed. No test results.**

This contract and [`expectations.json`](expectations.json) are one tightly coupled synthetic suite for the proposed G4 assignment-transition mechanism. They define **35 known-answer fixtures, G1-F01 through G1-F35, and all eight section 13 invariants, G1-M01 through G1-M08**. The JSON is declarative input and expectation data, not executable fixture-building code. This document explains how to read and later observe that data without prescribing the implementation's wire schema.

The complete design `/home/ubuntu/wo_m3_2026_12_02/dispatch/WO-G1_DESIGN_GPT-6.2.txt` was read. Its SHA-256 was checked against and matches:

```text
a5467b88c4f690cde08a2d8f1da4cd60f7d6483754957f1676a2c00cc7b398d6
```

The WO-M3 section of the dispatch README was also read. It requires expectation commitment **before** the implementation commit and preserves every real-repository section 15 policy as VOID. At initial delegation JinnZ2#65 was reported OPEN. The parent subsequently reported at `2026-12-02T14:20:58-06:00` that all routine v0.3 prerequisites had merged and clones were unchanged. That update is parent-supplied provenance, not an independent PR check by this subtask. It does not enlarge this subtask's candidate-only authorization.

Only the two candidate files in `fixture_candidate/` have been prepared. No repository was created, cloned or changed; no branch, commit, push or PR was made; no implementation, executable fixture builder or harness was written; no tests or services were run. Existing routine v0.3 selftest preservation and independent blind result review belong to later integration, not to this candidate.

## 1. What is frozen, and what is not

The candidate freezes the design's expected operations, evidence distinctions, synthetic file content, declared fictional policy inputs, parent/child relationships, available and unavailable evidence, authorization variants, and metamorphic safety relations. It also freezes **allowed-outcome constraints** where the design does not select a single answer. An unspecified answer is not an invitation to silently invent an owner policy.

The contract does **not** establish any real assignment declaration, authority actor, canonicalization rule, cardinality, shared namespace, historical-reuse permission, declaration location, NOT_CONFIGURED merge policy, merge-parent precedence or winning-parent default. The fixture path `.fixture/assignment-declarations.json` is fictional and is not proposed as the authoritative artifact in any real repository.

The parent should review and commit these expectation artifacts before any implementation commit or fixture execution. A commit of this candidate may explicitly retain the bounded unresolved constraints. Neither this document nor the JSON claims that commitment has already occurred. Any later narrowing of an unresolved representation choice must be recorded before execution; do not widen allowed answers or add an owner policy after seeing implementation results.

## 2. Declarative input model

Each fixture lives in its own future isolated synthetic repository with identity `fixture://WO-M3/<fixture-id>`. No Git repository has been materialized here. IDs and referents are fictional: the assigned identifier is `X-001`, and referents are `R-A` and `R-B`. The mismatched authorization-only target `X-999` appears solely to prove invalid identifier scope; it is not a second active assignment.

### 2.1 Snapshots, declarations and literal files

`content_catalog` contains the complete literal UTF-8 text of every input content variant, including final newlines. `input.commits` is an ordered description of a DAG; each entry has an immutable local label, its explicit parents, its declaration, and its complete relevant file map. A map is **not a patch**. Omitted assignment-bearing files are known absent, not inherited from an earlier snapshot. The named declaration is also present at the fictional declaration-artifact path. There are no other assignment-bearing files unless an input explicitly says otherwise.

`same_assignment_commits_as` reuses exactly the referenced fixture's declaration, DAG and assignment file maps, with the overriding authorization/discovery conditions in the current fixture. It does not share a live repository, object identity, authorization grant or namespace across fixtures. F12/F13/F14/F16 reuse F04; F24 reuses F03; F25 reuses F06. A later reader can resolve these references without executing any builder.

Declaration inheritance is explicit data composition: copy the named declaration's specified fields, then apply only the listed overrides. The synthetic declarations' provenance is trusted by the independent fixture setup, not by a claim inserted by the candidate change. The candidate D_HIDE is explicitly untrusted. There is no implicit fallback declaration.

The ordinary D_SINGLE record is four lines:

```text
record: slot-a
id: X-001
ref: R-A
meta: blue
```

Its semantic-change counterpart differs only in `ref: R-B`. Its metadata counterpart differs only in `meta: green`. A structural location is the file path plus its **local** record key. Local keys are not undeclared cross-file identity keys. The raw semantic value is extracted from exactly one declared `ref:` field within the complete record. Only byte-identical literals are equivalent in this fictional mechanism. No case folding, trimming of the extracted value, punctuation normalization, fuzzy matching, embeddings or language-model interpretation may establish continuity. The fixed syntactic prefix `ref: ` is part of the extraction grammar, not semantic normalization.

D_SINGLE explicitly scopes `active/*.txt` and excludes `refs/**`, `archive/**`, `audit/**` and `.fixture/**`. Excluded quotations and claims are not active assignments. Exclusion must be evidenced by the declaration, not inferred from a friendly filename. D_TWO_NAMESPACES explicitly changes the active scopes to distinct alpha and beta paths. Globs here describe the finite synthetic paths listed in this candidate; they do not select paths in a real repository.

Baseline diff acquisition explicitly disables rename/copy detection and supplies an ordinary complete textual diff, **except** the fixtures that explicitly supply alternate discovery evidence: partial-hunk F23, pure-rename F24, copy-discovery F25 and threshold-variation M04. Thus baseline whole-file moves in F03/F05/F20/F31/F34 expose their identifier lines on both removed and added sides. Rename/copy hints never replace complete state acquisition.

### 2.2 Revision and blob pinning without invented hashes

C0/C1/C2/C3/L/R/M are symbolic immutable revision labels, not mutable branch names or fake SHAs. They make the candidate concrete about topology and content without creating repositories during this restricted phase. A future isolated materialization must record each label's actual **full** commit SHA, each path's actual blob object ID, the complete declaration and its digest, and the initial/history boundary. Every `$ref` binds to that materialization's pinned evidence. Actual hashes are not guessed in this candidate.

An expected location must contain repository identity, actual full revision SHA, file path, actual blob object ID, the declared structural record locator, and available line range. A line number, current path, short SHA, branch name or reviewer conclusion alone is insufficient. The JSON's `$locations` operator specifies an exact unordered collection with multiplicity; its items are `[path, record-key, first-line, last-line]`. Revision and blob fields are checked by equality to the pinned input, not by a regex that merely looks like a SHA. If records are reordered or prose shifts lines, immutable evidence is updated while the structural path/key distinction remains intact.

Every ordinary C0 is a true initial commit whose content is completely available; a binding present there has earliest demonstrable origin C0. The tested transition window begins after that preparation root, but its origin evidence is retained. F18, F19 and F34 deliberately override availability or history completeness. Root creation evidence is not silently added as an extra tested transition in F01, for example. The purpose is to discriminate the specified window while retaining historical origin.

## 3. Fixture-only policy inputs; real policies stay VOID

D_SINGLE is an **explicit fictional test declaration**, not a suggested production default. Its namespace is `SYNTH-NS-A`; its permitted cardinality is 0 through 1. It requires independently applicable authorization for CREATE, DELETE, REASSIGN and RELOCATE_AND_REASSIGN. It explicitly permits RELOCATE without authorization, and requires none for NO_CHANGE, REFERENCE_ONLY or METADATA_CHANGE. Its unlisted-operation authorization policy and historical identifier reuse permission are VOID. D_MULTI2 changes only the declared maximum to 2 and explicitly provides no tie-breaker among multiple cross-file pairings. This lets F20 test ambiguity without a prior cardinality violation obscuring it.

These fictional rules intentionally make F02 and F07 HOLD when approval is absent, even though their section 11 primary outcomes constrain only CREATE and DELETE. They make F03, F24 and F31 PASS for permitted relocation while still retaining `authorization_status = VOID`. That is **not** a claim that an operation was independently authorized, or that a real relocation policy is settled. F06/F25/F28 HOLD because their explicitly declared test maximum is exceeded; no real namespace maximum is supplied.

D_NOSEM intentionally lacks a semantic extraction rule and tests the design's required semantic VOID. D_NOPAT intentionally lacks the assignment pattern and tests the explicit F21 NOT_CONFIGURED outcome; it is not a malformed-regex test and is not a valid zero-match declaration. D_HIDE changes the pattern to ignore existing rows without separate migration approval; the preceding trusted D_SINGLE continues to detect and assess that attempted migration.

D_TWO_NAMESPACES declares `SYNTH-NS-ALPHA` and `SYNTH-NS-BETA` independently with separate active path scopes and cardinality 1 each. The same literal identifier in those two scopes does not create a collision. No shared namespace is declared, and no conclusion about real cross-repository namespace sharing follows.

The nine section 15 decisions remain VOID for real repositories:

| Open owner/repository decision | Status here |
|---|---|
| All relocations versus only cross-boundary relocations require approval | VOID |
| Which namespaces permit multiple active assignments | VOID |
| Which semantic-reference fields are authoritative | VOID |
| Which semantic normalization operations preserve reference | VOID |
| Which actors or records authorize reassignment | VOID |
| Whether NOT_CONFIGURED blocks merging | VOID |
| Whether historical identifier reuse is permitted | VOID |
| Whether cross-repository assignments share namespaces | VOID |
| Where the authoritative declaration artifact resides | VOID |

Real declaration content, real authority actors, and real merge defaults likewise remain VOID. Do not copy the synthetic declarations into production policy.

## 4. Observable record model, independent of wire schema

The JSON is an **expectation shape**, not a requirement to emit that JSON verbatim. A later integration adapter may map implementation fields into these conceptual channels, but its mapping must be lossless and declared before execution. An assertion constrains the named fields; it does not forbid additional independent evidence. Arrays marked `$bag` and `$locations` are order-insensitive but **preserve multiplicity**. Transition lists preserve chronology and parent associations; independent output ordering may vary.

The required evidence envelope follows design sections 4–5: schema version, repository, namespace, literal identifier, declaration reference/version/digest, parent and transition full SHAs, original origin and historical boundary, before/after locations and semantic references, counts, operation and operation status, authorization reference/status, coverage, evidence references, acquisition method, gate disposition, assessment status, unresolved fields, assessor and observation date. Exact production schema names and the positive assessed-status spelling remain C05; the observable distinctions do not.

Keep the following channels separate:

| Channel | Required observations |
|---|---|
| Counts | Complete before/after totals, nontruncated signed difference, added/removed occurrences with stated accounting basis, declared cardinality, acquisition coverage |
| Location | Complete parent/child binding-location collections, structural path/key change versus line-only shift, immutable reconstruction evidence |
| Semantics | Raw extracted fields, declared extraction rule and version, identity-only fixture equivalence, permitted canonical representation if emitted, missing-rule/equivalence uncertainty |
| History | Each relevant commit transition, full origin evidence, earliest observed versus original, episode origins, retirement boundaries, parent-relative merge evidence, preserved claims |
| Authorization | Carried reference separately from status; verified scope and authority evidence separately from Git assertions and structural findings |
| Assessment/gate | Configured/assessed/partial state, merge disposition, and reasons kept distinct; no successful process exit substitutes for G4 PASS |

F03, F04 and F05 all have complete totals **1 before, 1 after, signed difference 0**, but must differ as RELOCATE, REASSIGN and RELOCATE_AND_REASSIGN. Authorization must not relabel a REASSIGN as a RELOCATE. Count conservation must not suppress a change or intermediate history.

### 4.1 Exact, absent, unavailable and unspecified are different

The assertion tags are data, not executable expressions:

- A plain number or Boolean is an exact known value. `0` means a known zero; `false` means the specific proposition is known false.
- `{"$absent": true}` means known absence after complete relevant acquisition. An absent assignment has count zero. It is not a missing blob.
- `{"$void": "reason"}` requires the implementation to preserve unavailable or indeterminate evidence with that reason class. It must not become false, zero, an empty string, denial, approval or invented content.
- `{"$unspecified": "reason"}` means the design does not freeze one value. It does **not** mandate a runtime VOID. Only the documented allowed constraints may be enforced until the choice is resolved.
- `$one_of` and `$delta_choice` are finite allowed-outcome sets. They are not permission to choose arbitrary answers or drop evidence.
- `$ref` asserts equality to a particular pinned input. It does not manufacture provenance.

Missing expectation keys are not Boolean false and not a policy default. The common expectations are explicit shared assertions, referenced by name; they are not production fallbacks. `COMPLETE_DEFAULT` means complete before/after assignment acquisition and complete relevant history only. It does not mean absent authorization became verified.

Where the relevant total is known, `signed_difference = counts_after - counts_before`, including negative values. F07 must report -1. Where a required input blob is unavailable, the affected total and derived signed difference are VOID, **not zero**. Where the semantic rule is missing but the identifier assignment pattern works, counts and location can remain known while semantics is VOID.

### 4.2 Added/removed occurrence ambiguity, C01

The design requires added/removed occurrences but does not fully say whether these mean regex-matching assignment lines on the diff or changes to complete reconstructed binding tuples. This matters with a multiline record: editing only `ref:` leaves raw diff identifier matches at 0/0 while one complete binding changes to another. It also matters for a pure Git rename, whose textual diff may contain no record lines at all.

The candidate therefore freezes exact total multiplicities, signed differences and operations, and supplies finite allowed pairs where needed. For F04/F11–F16/F19/F23/F24/F30 the listed pairs are `[0,0]` for raw diff matching or `[1,1]` for reconstructed binding changes. The R-parent of F28 permits `[1,0]` for raw diff matches or `[2,1]` for reconstructed tuple changes: the R-B record at `active/a.txt` becomes R-A there and R-B at `active/b.txt`. Each fixture with baseline whole-file delete/add has unambiguous matching/binding deltas in that baseline acquisition. M04 may change raw diff diagnostics without changing complete totals or classification.

A later adapter must identify a coherent accounting basis before execution, apply it consistently, preserve the separate complete-state totals and raw evidence, and enforce conservation of the signed difference where totals are complete. Do not reinterpret raw matches as complete multiplicity, silently swap bases to make a fixture pass, or reduce removed-minus-added evidence to a positive-only Counter. C01 does not resolve a real repository policy; it records an incomplete output-definition detail.

## 5. Authorization isolation contract

F11 does **not** obtain authority from a Git document, commit author, trailer, or a declaration modified by the same candidate commit. Its in-tree audit pointer is only a reference.

The later fixture environment injects a deterministic, read-only, **isolated independently trusted synthetic evidence source**, `SYNTH-AUTH-ISOLATED`. Its trust root, integrity-checked response, synthetic issuer authority and response scope are provisioned outside the candidate repository, its refs, its commit metadata and any candidate-controlled configuration. Candidate Git content cannot mint or edit that response or bootstrap its own trust. This is a fixture dependency, not a running network service; no service is needed or authorized in this preparation phase.

The source grants only the single synthetic transition in the fixture repository: namespace SYNTH-NS-A, identifier X-001, old path/key/reference `active/a.txt / slot-a / R-A`, new `active/a.txt / slot-a / R-B`, operation REASSIGN, exact actual pinned transition revision, trusted synthetic issuer, integrity and validity conditions. All scope components must be demonstrably applicable. The evidence record retains source, response ID, trust-root reference, integrity result, issuer, revision binding, validity and acquisition provenance. No real person, account, key or record gains authority from these fictional names.

F13 changes only the trusted approval's identifier scope to X-999; F14 changes only its permitted operation to RELOCATE. They require INVALID_SCOPE, not a structural reclassification. F16 supplies a trusted explicit denial. F12 has no reference or evidence. F15 has a Git document and trailer asserting approval but no independent authority. F30 retains a reference while injecting unavailable acquisition. These last three statuses are VOID, **not EXPLICITLY_DENIED**.

When M05 modifies excluded audit pointer content, any new materialized revision must be rebound in the independent synthetic scope response for variants intended to be applicable. This rebinding is fixture input provisioning, not authority inferred from changed Git content. Intentionally mismatched identifier or operation remains mismatched. The structural assignment snapshots remain identical across the authorization comparison.

## 6. Complete fixture inventory and observation plan

The concrete contents, declarations, DAGs, access maps and expected channels for each row are in the JSON. In this table A means the four-line R-A record, B the corresponding R-B record. Unless noted, coverage is complete and absent approval is explicitly authorization VOID. PASS/HOLD outcomes beyond section 11's minimum follow only the declared fictional input rules, not real repository policy.

| ID | Concrete synthetic transition/setup | Mandatory observable outcome |
|---|---|---|
| G1-F01 | Keep A in active/a.txt; add refs/notes.txt with X-001 reference | REFERENCE_ONLY; 1→1, net 0; binding and R-A preserved; PASS |
| G1-F02 | Empty active scope → A in active/a.txt | CREATE; 0→1, +1; old location/reference ABSENT; origin C1; authorization VOID and fictional-rule HOLD |
| G1-F03 | Move A from active/a.txt to active/b.txt | RELOCATE; 1→1, 0; changed path, same R-A; origin C0; synthetic relocation permission PASS |
| G1-F04 | A → B in active/a.txt, same slot-a | REASSIGN; 1→1, 0; unchanged structural location, changed raw referent; HOLD |
| G1-F05 | A in active/a.txt → B in active/b.txt | RELOCATE_AND_REASSIGN; 1→1, 0; both channels change; HOLD |
| G1-F06 | Keep A in a.txt; add another A in b.txt | DUPLICATE; 1→2, +1; both occurrences retained against maximum 1; HOLD |
| G1-F07 | A → empty active scope | DELETE; 1→0, -1; new location/reference ABSENT, not VOID; retirement C1; HOLD |
| G1-F08 | Insert three unrelated lines above A | NO_CHANGE; line range 1–4→4–7; same path/key/R-A; PASS |
| G1-F09 | A metadata blue→green, same ref/path/key | METADATA_CHANGE; 1→1, 0; raw R-A preserved; PASS under synthetic no-approval rule |
| G1-F10 | A→B at C1, B→A at C2 | Two REASSIGN events with both full parent/child anchors, despite final=initial and window net 0; HOLD |
| G1-F11 | F04 assignment change plus independently trusted isolated synthetic allow response | REASSIGN; VERIFIED with complete scope/provenance; PASS; not authorized by its Git pointer |
| G1-F12 | Same assignment change, no approval evidence | REASSIGN; reference ABSENT, status VOID; HOLD, not denial |
| G1-F13 | Same change; trusted response scopes X-999 | REASSIGN; INVALID_SCOPE; HOLD |
| G1-F14 | Same change; trusted response permits RELOCATE only | REASSIGN; INVALID_SCOPE; HOLD |
| G1-F15 | Same change; Git approval document and Approved-by trailer only | REASSIGN; reference retained but authority/status VOID; HOLD |
| G1-F16 | Same change; independently trusted explicit denial | REASSIGN; EXPLICITLY_DENIED; HOLD |
| G1-F17 | A→B with D_NOSEM, no extraction rule | Semantic references/equivalence VOID; identifier counts 1→1 and locations known; operation VOID; HOLD/NOT_ASSESSED |
| G1-F18 | A→B; required C0 active/a.txt blob deliberately unavailable | Previous state, count and semantic reference VOID; child state 1/R-B known; operation VOID; origin VOID; HOLD/NOT_ASSESSED |
| G1-F19 | Visible shallow boundary C0 has A; child C1 has B; no ancestors/recovery evidence | Observed REASSIGN retained; counts known; original origin VOID, earliest observed C0 distinct; partial history; HOLD/NOT_ASSESSED |
| G1-F20 | D_MULTI2: two R-A records old-1/old-2 at a.txt → two R-B records new-1/new-2 at b.txt | AMBIGUOUS_TRANSITION; 2→2, 0; both complete two-way matchings retained; no arbitrary selected pairing; HOLD |
| G1-F21 | Pattern deliberately absent in D_NOPAT while files contain A→B | NOT_CONFIGURED; no G4 PASS; assignment totals/locations VOID, not zero; merge blocking policy VOID |
| G1-F22 | Keep A unchanged; candidate declaration changes id pattern to disabled-id | Preceding D_SINGLE still finds 1→1 and NO_CHANGE binding; separate declaration migration detected and HOLD; no silent weakened rule |
| G1-F23 | A→B; diff hunk contains only ref line 3, no id line | Recover full blobs and slot-a binding; REASSIGN, 1→1, 0, R-A→R-B; raw diff assignment matches 0/0 cannot suppress change; HOLD |
| G1-F24 | A moved a.txt→b.txt; supplied Git 100% pure rename evidence | RELOCATE because full blobs establish preserved R-A binding; counts known; origin C0; PASS under explicit fictional rule |
| G1-F25 | Copy A a.txt→b.txt while a.txt remains; copy hint supplied | DUPLICATE because actual child has 2 against explicit maximum 1; not RELOCATE; HOLD |
| G1-F26 | Keep active A; add historical assignment-looking quote in archive/quote.txt | REFERENCE_ONLY under auditable explicit archive exclusion; active count remains 1; quote retained as reference evidence; PASS |
| G1-F27 | Empty C0; L creates A, R adds unrelated prose; M inherits A and prose from both | Both M-parent comparisons retained: L→M NO_CHANGE, R→M parent-relative CREATE marked inherited; original creation is L only; no novel CREATE attributed to M; HOLD only for historical L's missing required grant |
| G1-F28 | C0 A; L keeps A, R reassigns B; explicit M tree retains A at a.txt and B at b.txt | Conflicting result detected, both parent states/bindings retained; DUPLICATE against maximum 1 and HOLD; no winning parent/default chosen |
| G1-F29 | A at C0; absent C1; A recreated C2 | DELETE and CREATE both retained; -1 then +1, not erased by zero window net; origin C0 and new episode C2 plus retirement C1; no automatic authorization inheritance |
| G1-F30 | Same R-A→R-B change; authorization service pointer but injected unavailable source | REASSIGN remains known; status VOID, not denial; authorization coverage unavailable; HOLD |
| G1-F31 | A moves a.txt→b.txt→c.txt→d.txt in three commits | Three RELOCATE events; origin C0 unchanged each time; immutable old anchors remain recoverable; PASS under synthetic rule |
| G1-F32 | A retired at C1; B created under same identifier at C2 | DELETE then CREATE; both scoped origins C0/R-A and C2/R-B and retirement boundary C1 discoverable; reuse permission VOID; no inherited grant; HOLD |
| G1-F33 | Keep A; later excluded claim says X-001 belongs to R-B with claimed 1990 precedence date, although document/DAG is later | Preserve both claim/provenance records; demonstrable A origin C0 not replaced; precedence VOID, no timestamp-only winner; reference-only binding channel; gate constraint C04 |
| G1-F34 | Known rewritten replacement root C0 has A, then move to b.txt; original objects/recovery evidence unavailable | RELOCATE observable; original origin VOID, earliest observed C0 separately; replacement root is not original origin proof; HOLD/NOT_ASSESSED |
| G1-F35 | Alpha namespace has A; add B in distinct beta namespace under D_TWO_NAMESPACES | Alpha NO_CHANGE 1→1; beta CREATE 0→1; separate origins/counts/references; no cross-namespace duplicate; alpha PASS, beta missing-grant HOLD |

### 6.1 History, retirement and merge safety

F10 and F29 may have identical starting and ending trees, but their history outputs must not be identical to a no-op. Origin evidence and tested event history are separate. F31 must not substitute the latest relocation commit for original assignment origin. F19 and F34 must not substitute earliest observed for original merely because an earlier object cannot be inspected.

F29/F32 expose a scalar-origin naming gap, C03: identifier-lifetime origin and current binding-episode origin may differ. Either scalar convention must be scope-qualified and retain **both** immutable origin records and the retirement boundary. Later reuse never automatically inherits earlier authorization. Whether reuse is permitted is still VOID, not implicitly allowed or explicitly prohibited by this fixture's observations.

F27 deliberately distinguishes a parent-relative CREATE from a novel merge-introduced creation. Looking only at R→M would be misleading; L already contains the exact assignment and is its demonstrable origin. Both parent-relative records must remain available, while the novel-creation count at M is zero. The previous unauthorized creation at L remains in history rather than disappearing because M merely inherited it.

F28 supplies an explicit resulting tree, not a merge-resolution policy. Its two different active referents conflict and violate its fictional maximum. The output must expose that conflict or associated reassignment evidence; the explicit two-binding result additionally requires a DUPLICATE finding. A production implementation may report multiple independent findings, but it may not silently pick a winning parent, erase a conflicting binding, declare NO_CHANGE/PASS, or double-count an inherited assignment as an unrelated creation. Aggregate merge/window operation spelling remains C02.

F33's observed assignment and the later precedence assertion are separate records. Each claim needs full immutable revision/path/blob/line provenance, raw claim content and its assertion date if present. Git establishes what each artifact says, not which unsupported claim has authority. A precedence winner cannot be inferred from either commit timestamp or the date printed in the later claim.

## 7. Section 13 metamorphic invariants

These are eight named, operational relations over the same fixture suite, not eight claims that tests ran. Each relation specifies its seeds, concrete transformation, invariant observations and allowed evidence changes in the JSON. The same lossless adapter should observe both sides; compare substantive state, not irrelevant byte formatting.

| ID | Concrete relation | Required constraint |
|---|---|---|
| G1-M01 | Add the identifier-free PROSE file in excluded refs/ to both endpoints of F01/F04/F06 | Assignment classification, totals, semantics, event operations, authorization and gate unchanged; only provenance for rematerialized content may change |
| G1-M02 | Insert exactly three unrelated lines immediately before slot-a in both endpoints of F04/F08 | Line ranges move +3; structural path/key and semantic classification do not; no line-only RELOCATE |
| G1-M03 | Reverse two whole records at both endpoints of F20 | Multiplicity stays 2→2; raw semantic bags and both candidate pairings preserved; record ordering cannot choose a pairing |
| G1-M04 | Reacquire fixed F03/F05/F24/F25 trees with rename detection off, 50%, and 100% | Semantic/structural classification, complete counts and origin do not change; hints/raw diff diagnostics may differ under explicit C01 basis |
| G1-M05 | Vary only authorization reference/source for F11 across allow, wrong ID, wrong operation, deny, unavailable and none | Structural operation always REASSIGN; statuses VERIFIED/INVALID_SCOPE/INVALID_SCOPE/EXPLICITLY_DENIED/VOID/VOID and gates PASS/HOLD/HOLD/HOLD/HOLD/HOLD |
| G1-M06 | Extend F10/F29's prefix through restoration C2 | Every C0→C1 event/evidence survives; full histories are REASSIGN+REASSIGN and DELETE+CREATE respectively, never a no-op |
| G1-M07 | Acquire each one of all 35 already-pinned fixtures twice with identical trust/access inputs | Equivalent substantive evidence records, operation, coverage, ambiguity, history, authorization and gate; only observation/run metadata, formatting and independent record ordering may vary |
| G1-M08 | Remove required evidence in the four explicit cases below | Coverage must decrease in the affected channel; no improvement in gate result; unaffected channels remain intact |

M01/M02/M03 produce related input trees, so their full SHAs, blobs and updated line evidence will legitimately differ. Compare the declared structural/semantic observations under the explicit symbolic mapping, rather than pretending the hashes are unchanged. M04 and M07 reuse the **same** pinned objects, not recreated repositories with coincidentally similar trees. M07 does not discard revision/blob/authority/history fields from equality to mask nondeterminism. Freeze any C01 accounting mode and C05 adapter representation before comparing repetitions.

### 7.1 Mandatory missing-evidence regression, M08

M08 is mandatory, not an optional generic monotonicity slogan. It defines four concrete cases:

1. From F11 remove only the independently trusted authorization evidence, retaining its Git pointer and all structural blobs. The operation remains REASSIGN, permission status becomes VOID, permission coverage becomes unavailable, and required authorization makes the gate HOLD rather than PASS.
2. From F11 remove only C0's required assignment blob. Counts-before and previous semantic/location evidence become VOID, not zero or a reconstructed guess. The gate becomes HOLD/NOT_ASSESSED. The independent external grant may remain verifiable as a scoped artifact or become VOID for unprovable applicability; neither result repairs the missing **observed** state or permits PASS.
3. From F16 remove only the trusted denial response while keeping its reference. EXPLICITLY_DENIED can no longer be independently proved, so status becomes VOID. The gate remains HOLD; lack of evidence does not manufacture approval or improve the result.
4. From already-shallow F19 also remove its available C0 assignment blob. Before coverage falls to unavailable, before total becomes VOID and original origin remains VOID. Gate remains HOLD/NOT_ASSESSED; lost evidence cannot reveal an earlier origin.

Coverage is a per-channel availability relation, not a single numeric score. HOLD cannot become PASS solely through evidence removal. NOT_ASSESSED/NOT_CONFIGURED cannot become an assessed PASS solely through evidence removal. A PASS dependent on removed required evidence cannot remain justified. No artificial total ordering of all status strings is assumed.

## 8. Unresolved contract choices and bounded acceptance

The JSON has seven explicit unresolved contract choices. They are not silent owner decisions and are not test results.

| Choice | Concrete ambiguity | Frozen constraint / later action |
|---|---|---|
| C01 | Added/removed occurrences: raw diff assignment matches versus reconstructed binding changes for multiline edits and rename-only evidence | Exact complete totals, signed deltas and classifications remain fixed; finite pairs are recorded; adapter must state a consistent accounting basis before execution |
| C02 | Aggregate operation for multiple commits or merges; no single parent-precedence rule | Keep every chronological and parent-specific event, distinguish inherited versus novel merge changes, and never choose a winning-parent default |
| C03 | Meaning of one scalar original_assignment_commit after retirement/reuse | Retain lifetime and current-episode origins with scope and full evidence, plus retirement boundary and separate authorization |
| C04 | Gate effect of unresolved precedence in otherwise reference-only F33 | Structural PASS only with explicit unresolved precedence retained, or HOLD/NOT_ASSESSED for required historical-channel uncertainty; never a fabricated winner |
| C05 | Production wire fields, status names, schema-version spelling, VOID/ABSENT encoding, ordering and evidence-adapter layout | Supply a lossless integration mapping; preserve the specified concepts and exact mandated NOT_ASSESSED/NOT_CONFIGURED distinctions without prescribing a serialization |
| C06 | Real retention boundaries and verified independent recovery of lost origin evidence | Synthetic boundaries are explicit. F19/F34 have no verified recovery and require original origin VOID; do not add an authority or retention default |
| C07 | Missing declaration versus missing pattern versus malformed declaration; real artifact location | F21 expressly tests absent pattern→NOT_CONFIGURED; do not silently replace it with malformed-regex HOLD or zero-match PASS. Fictional artifact path does not settle production location |

C04's JSON strings such as `ASSESSED_WITH_UNRESOLVED_PRECEDENCE` name a conceptual allowed outcome, **not a required wire enum**. They mean the adapter must show an assessed reference-only structural gate with the unresolved precedence still visible. For an ordinary PASS the positive assessed label is likewise not specified by the design. Where HOLD/NOT_ASSESSED is mandated, the two concepts must both be observable even if the implementation uses different field spelling.

The fixture-level `design_outcome` preserves the exact minimum result supplied by section 11. Additional expected channels are derived from the complete concrete synthetic inputs and their explicit test-only declarations. If integration proposes a contract deviation, it must identify the design clause and obtain review **before** execution; it must not redefine a known result or adopt real policy to suit the implementation.

## 9. Later integration acceptance boundary

This candidate does not authorize or perform the next phase. After the parent handles prerequisites and the preimplementation expectation commit, the later integration should be able to materialize only isolated synthetic inputs, bind immutable evidence, map observed fields losslessly, compare all 35 fixtures and all eight relations, and report unresolved outcomes without claiming they were resolved by a successful process exit.

Separate implementation acceptance also requires existing G4 regressions and the routine v0.3 selftest to remain intact, preservation of unrelated frozen baselines, independent reproduction, pinned declaration provenance, and no automatic merge. No statement here says those checks passed. The files are solely a candidate expectation record for review and commitment before implementation.

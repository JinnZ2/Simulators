# WO-M3 post-freeze synthetic fixture harness

Python **3.8 or later**, standard library and local Git only. No services, network, packages, credentials, real authority, real declarations, branch/push/PR operations, or real-repository writes are needed. The implementation is supplied explicitly; this harness does not implement `audit_assignments`.

## Frozen inputs

Parent-reported preimplementation expectation freeze: `f4e4fb1e52cbaaed2905f95e0097e395b6439086`. `--expectations` must match the exact frozen bytes, SHA-256 `765944418c11b2578137a37b596bb4127d92e6cc9b6cdd618524e6222cce003d`; changed answers are rejected. The stale candidate-stage status strings inside the JSON are preserved, not rewritten.

The frozen contracts were read in full. Other source digests:

| Artifact | SHA-256 |
|---|---|
| FIXTURE_CONTRACT.md | `8e00a20baf41649175e48cc204e327b39ee1d4659a508e694526ea2b37504bad` |
| INTEGRATION_CONTRACT.md | `7748cb60c71424c7cfdb7a06a79e6cb36e0e79e1016351b4a4c412feaaef2cca` |
| WO-G1_DESIGN_GPT-6.2.txt | `a5467b88c4f690cde08a2d8f1da4cd60f7d6483754957f1676a2c00cc7b398d6` |

## Run

Keep the three harness modules together:

```sh
python3 test_assignment_records.py \
  --tool /absolute/path/to/tools/agent_preflight.py \
  --expectations /absolute/path/to/audit/wo-m3/expectations.json \
  --output /absolute/path/to/synthetic-results
```

This calls only the agreed programmatic `audit_assignments(repo, base, head, declaration_path, repository, authorization_provider, evidence_overrides, rename_threshold)` interface. It does not call a real-repository preflight or selftest. The caller's output directory must be writable. During this delegation all outputs are confined to this candidate directory.

Every invocation allocates a **new `run-NNNN/`**; previous runs are never overwritten. Exit `0` means all 35 fixture groups, all eight relation groups, all assertions and all coverage/safety checks passed. Exit `1` means acceptance failed. Exit `2` means materialization-only or a harness/integration error, **never PASS**. A successful subprocess exit is not treated as an assignment gate disposition.

```sh
# Input construction only; deliberately exits 2 / NOT_EXECUTED.
python3 test_assignment_records.py --materialize-only \
  --expectations /absolute/path/to/expectations.json --output ./materialization-check

# Harness-only negative controls; does not load the implementation.
python3 harness_selftest.py --output ./harness-selftest.json
```

The parent provisioned genuine Python 3.8.20 at `/home/ubuntu/wo_m3_2026_12_02/test-env/bin/python3.8` for compatibility checks; the delivered modules do not depend on that absolute location.

## Synthetic construction and isolation

`fixture_support.py` resolves each frozen `same_assignment_commits_as` reference as data composition, then creates a separate **bare synthetic Git repository** for each fixture/variant. No Git objects, live repository, namespace, or grant are shared between fixtures. `fixture://WO-M3/<fixture-id>` is the repository identity. Every commit is a full tree made with Git plumbing, not an inherited working-tree patch. Commit messages include fixture identity and variant; dates are fixed, with F33's explicitly frozen timestamps retained. The manifests bind every label to its actual full commit/tree SHA, every complete file to its actual blob ID and SHA-256, and each declaration to its literal JSON and digest.

The prose grammar translation is fixed by INTEGRATION_CONTRACT: record `^record: (.+)$`, semantic `^ref: (.+)$`, metadata `^meta: (.*)$`, groups 1, literal identity with explicit empty normalizations; assignment regex, scopes, exclusions, cardinality and authorization mapping copy the frozen declarations. Absent pattern/semantic rule is **omitted**, not substituted with a zero-match regex. Declaration provenance identifies the frozen catalog and the independent fixture operator; this creates no production rule. F22's candidate declaration never replaces the pinned trusted base declaration in the invocation.

F19 has a genuine Git shallow boundary: C0 has an actual parent commit SHA, Git's `shallow` file marks C0, the ancestor commit object is removed, and Git recognizes the repository as shallow. F18/M08 use the explicit removal-only `[actual_sha, path]` fault map. F34 supplies `history_incomplete=True` with an explicit known-rewritten reason. No override can supply content, origin or authority.

`TrustedAuthorization` and `external-trust.json` live **outside** each candidate Git repository. A receipt is independently provisioned for one fixture/revision with repository, namespace, literal identifier, previous/new path+locator+raw referent, operation, issuer, trust root, integrity and validity. The callback compares request scope against that fixed receipt; it never creates a grant by copying candidate request values. Wrong-ID/wrong-operation receipts remain mismatched. Missing independent evidence has no allow/deny decision; in-Git approval text/trailers are never authority. M05 rebinds receipts only through independent fixture provisioning after rematerialization. M08 removes trust/response without removing carried reference.

## Declared adapter and assertion boundaries

`expectation_assertions.py` is a **lossless evidence adapter/evaluator**, not an oracle which fills missing tool fields. Direct record names follow the published API notes. Literal `VOID` and `ABSENT` are mandatory distinct encodings. Missing observations fail; unmapped constraints additionally become **UNASSERTED**, which blocks acceptance. Counts remain signed integers; Booleans cannot substitute for integers. Bags preserve duplicates. Locations compare exact fixture repository/full revision/path/blob/local key/line ranges to independent manifests, not SHA-shaped strings.

The following representation-only mappings are explicit:

- Symbolic labels select emitted full-SHA parent/child records and resolve expected immutable references. Declaration catalog names map from exact emitted declaration digests to pinned catalog entries; they do not supply missing provenance.
- Window totals and state collections are selected/recombined from emitted parent-specific records, retaining every event and namespace. Semantic literal equality and structural path/key equality may be calculated from the emitted complete collections; no missing semantic output is recovered from a manifest.
- C01 is fixed **before execution** to `RAW_DIFF_ASSIGNMENT_MATCHES`. Only the first raw-diff pair in each frozen finite allowed-pair list is accepted. Complete binding changes are a separate channel. Baseline rename discovery is disabled except F24's genuine `100%` rename acquisition. F23 uses actual zero-context diff acquisition, preserving full-blob reconstruction assertions.
- Candidate pairings map emitted full binding pairs to their emitted local locators for exact two-matching comparison; all full binding evidence remains in raw observations.
- Historical episodes map emitted origin commits, complete binding semantic literals and retirement boundary lists. Identifier-lifetime scalar scope and current episode origin are independently checked. Empty parallel branches are not falsely assigned a future origin.
- A Git-carried authorization artifact's path/revision/trailer is selected from the emitted authorization evidence associated with the emitted reference. The raw callback response is retained nested under `verifier_response`; no field is fabricated at top level.
- Claims use emitted immutable artifact anchors and raw text. A raw literal `Claim: X-001 belongs to ...` with its printed precedence/document dates is parsed into the frozen claim channel; this records what the artifact asserts, not authoritative semantic continuity, origin or precedence. Demonstrable assignment claims use emitted raw semantic fields and origin locations.
- Conceptual causal `reason` prose is checked by explicit structural/auth/coverage predicates, not by demanding identical English sentences. `UNSPECIFIED` imposes no newly invented scalar answer; its bounded C01–C07 evidence/safety constraints are separately enforced. C04's conceptual positive-assessment string maps to actual `ASSESSED` only with explicit unresolved precedence retained.

All required record-envelope fields, immutable origin evidence, semantic extraction rule/version, raw/canonical identity, complete-state counts/cardinality, gate/assessment separation and declared authorization scope are additionally asserted. No adapter can turn an absent output into a known zero, an empty list, denial, approval, origin, selected pairing, or PASS.

The F25 frozen copy-discovery condition has no dedicated API injection argument. Its complete-tree copy candidate evidence, if emitted, can be checked as discovery-only evidence; it cannot prove semantic continuity or turn a retained-original duplicate into relocation. Any unsupported supplied-hint constraint must be reported explicitly, not silently counted green.

## Relations and denominators

There is exactly one printed/result group per **G1-M01 through G1-M08**. Subcase/assertion counts are preserved inside each group, not substituted for the eight-group denominator.

- M01: unrelated identifier-free prose on all three seeds.
- M02: exact three-line shifts on both endpoints of both seeds; line evidence checked +3.
- M03: reverse complete records, preserve multiplicity and both matchings; swap line ranges.
- M04: same pinned input at rename disabled/50/100 for all four seeds.
- M05: all six independently provisioned authority variants; structural REASSIGN unchanged.
- M06: same-repository C1 prefix versus full restoration history for both seeds.
- M07: **all 35** already-pinned inputs acquired a second time with the same trust/fault inputs. Whole substantive evidence equality preserves hashes, blobs, scopes, counts, historical boundaries, denial, ambiguity and unresolved fields. Only exact documented run/observation metadata and independent collection ordering are normalized.
- M08: **all four mandatory removals**, explicit affected-channel coverage decrease, no gate improvement, VOID rather than zero, and unchanged unaffected after/structural evidence.

## Output evidence

Each run preserves the frozen expectation bytes, exact harness-source snapshot/digests, exact implementation-source snapshot/digest, `run-manifest.json`, per-fixture/variant full Git manifests and declaration translations, independent synthetic trust receipts, exact API invocation/fault maps, callback requests, tool stdout/stderr, **raw observations saved before assertions**, input/tool read-only fingerprints, per-group assertion results, aggregate `assertion-results.json`, machine-readable `constraint-coverage.json`, and concise `VERDICT.txt`.

A first failing run is evidence, not something to overwrite. Later adapter mapping repairs must be documented separately from implementation changes/failures and produce another run. Frozen expectations/allowed outcomes must not be tuned to observed output.

Synthetic success does not approve G9, settle any real section 15 policy, establish real authorization, preserve the original eleven routine selftests by implication, or replace independent reproduction/blind review. Those parent-owned integration criteria remain separate. **No automatic merge.**

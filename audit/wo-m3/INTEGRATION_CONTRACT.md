# WO-M3 integration contract — fixed before implementation

License: CC0. This document fixes implementation/observation choices, not real repository policy. The verbatim design and candidate expectations remain unchanged. The candidate's NOT_COMMITTED status describes its preparation stage; the Git commit containing this document is the expectation freeze. No implementation or executable fixture harness exists at this freeze.

## Selected bounded choices

C01: added_occurrences/removed_occurrences use explicitly labelled RAW_DIFF_ASSIGNMENT_MATCHES, scoped by the trusted declaration, with rename discovery disabled by default. Preserve complete binding changes separately and complete counts regardless of diff hints. Metadata-only and multiline referent-only edits have raw assignment deltas 0/0. Missing complete state makes affected primary deltas VOID. Signed difference is complete after minus before, never positive-only subtraction. Rename threshold variants may alter only raw diagnostic deltas.

C02: emit a collection of chronological, parent-specific records, not a single collapsed branch operation. Merges mark inherited parent-relative creations and distinguish novel merge-result findings. No winning parent is selected.

C03: original_assignment_commit means identifier-lifetime demonstrable origin, scope-qualified. Also preserve current episode origin, every episode's referent/location evidence and retirement boundary; never transfer authorization over retirement.

C04: F33 may report structural PASS/ASSESSED with precedence_resolution VOID and both claims' immutable evidence. It must not resolve a winner. Required unavailable historical evidence still yields HOLD/NOT_ASSESSED.

C05: explicit strings VOID and ABSENT distinguish unknown from known absence; lists preserve multiplicity. A positive assessment is ASSESSED. Record envelope follows design sections 4–5; a lossless harness adapter can map exact wire fields, but may not generate missing evidence or bypass assertions. Repeat comparisons omit only observation/run metadata. Record fields with multiple values use lists; no implicit status ordering.

C06: inspect all locally reachable history and expose its boundary; unavailable/shallow/explicitly known rewritten history yields origin VOID and HOLD/NOT_ASSESSED. Explicit test-only evidence overrides can only remove coverage, never add or recover evidence. No real retention/recovery policy is established.

C07: declaration location is an explicit CLI/Python argument, never auto-discovered or defaulted. Read from the pinned trusted base revision; do not adopt candidate declaration changes. Missing declaration or assignment pattern is NOT_CONFIGURED; malformed structures/regex are HOLD. NOT_CONFIGURED's merge-blocking policy remains VOID.

## Python integration surface

Implement in tools/agent_preflight.py, Python >=3.8, stdlib/local Git only:

`audit_assignments(repo, base, head='HEAD', declaration_path=None, repository=None, authorization_provider=None, evidence_overrides=None, rename_threshold=None)` returns a JSON-serializable dict with records, declaration_migrations, boundaries, coverage_status, gate_disposition and assessment_status. Resolve input refs to full SHAs once. `records` contains parent-specific section 4–5 evidence envelopes; summary does not replace history. Missing configuration is observable and is never G4 PASS.

`evidence_overrides` is an operator-owned test/acquisition fault map: unavailable_blobs is a list of [full revision, path], and history_incomplete/reason may mark known rewritten or unavailable history. Overrides cannot supply replacement content, authority, or origin proof. The harness must genuinely materialize shallow Git boundaries for F19 where feasible.

`authorization_provider` is a caller-provisioned read-only verifier callback receiving a scoped transition request. It is NEVER loaded/executed from the candidate repository, declaration, trailer or environment. Its response must retain reference, acquisition status, issuer/authority, trust_root, integrity result, validity, decision and exact scope. Scope includes repository, namespace, identifier, previous and new bindings (path, structural_locator, semantic_reference), operation and full revision. VERIFIED requires all scope fields to match plus independent authority/integrity/validity. Trusted wrong scope is INVALID_SCOPE; trusted matching DENY is EXPLICITLY_DENIED; absent/unavailable/unverifiable is VOID. This is an explicit external trust dependency, not Git proof. The CLI does not invent a verifier or trust a candidate JSON approval. Synthetic harness callbacks provision only fictional authority out of tree.

CLI additions: explicit `--assignment-declaration PATH`, optional structured report output via `--assignment-report PATH` (an explicit output side effect), and optional `--assignment-head` if needed. Existing invocations/check signature remain backward compatible; append optional keyword arguments. Preserve all original 11 selftest checks and unrelated G1/G3/G5 logic. No real declaration is shipped/enabled.

## Declaration wire grammar

Use JSON schema_version '1', version and provenance plus a namespaces list. Each namespace declares namespace, paths, exclude, identifier_pattern, assignment_pattern, id_group, record_start_pattern (capture group locator), semantic_pattern (capture group semantic_group), semantic_rule_version, metadata_pattern, normalizations, cardinality {min,max}, authorization mapping, reference_pattern, history {scope:'ALL_AVAILABLE',required:true}, and reuse_permission. These are explicit opt-in values; absent authoritative fields remain VOID rather than defaults. Semantic extraction is regex within complete declared record boundaries. No fuzzy equivalence, code execution or semantic normalization is provided; explicit empty normalizations means literal identity. Unknown normalization declarations cannot silently pass. Nonsemantic metadata comes only from declared metadata_pattern. The harness translates the frozen fictional declarations' natural-language extraction grammar to these exact regex rules and records the translation. It must not alter their policy or content.

For synthetic inputs: record_start_pattern is '^record: (.+)$'; semantic_pattern is '^ref: (.+)$'; metadata_pattern is '^meta: (.*)$'; assignment_pattern is the frozen '^id: (X-[0-9]{3})$'; id_group and semantic_group are 1. Paths/exclusions/cardinality/auth mappings copy the frozen declarations exactly. This grammar and .fixture path are NOT real defaults.

## Claim and overlap

Scope: tools/agent_preflight.py; new audit/wo-m3/ fixture contract/results; new fixture harness and tool documentation; additive navigation entry only in a separate index commit. No workflow/routine/rule changes, automatic indexes, unrelated baselines, or merges.

Perplexity WO-P1a overlaps tools/agent_preflight.py: JinnZ2#64, Simulators#356, AI-Consciousness-Sensors#94, method-layer#63. Those changes are G3 failure handling, independent of this G4 extension. Their branches are untouched. Preserve original G3 scope here; merge ordering and eventual resync/reconciliation remain HOLD. WO-M3 drafts cannot approve G9 or section 15 decisions.

All nine design section 15 policies remain VOID. No test declaration, synthetic verifier or successful fixture result establishes a real assignment rule, authority or permission.

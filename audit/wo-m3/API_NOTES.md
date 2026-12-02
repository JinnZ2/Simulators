# WO-M3 implementation API (pre-execution wire layout)

The implementation will expose exactly `audit_assignments(repo, base, head='HEAD', declaration_path=None, repository=None, authorization_provider=None, evidence_overrides=None, rename_threshold=None)` from `tools/agent_preflight.py`. No fixture ID dispatch or production declarations are used.

## Wire layout

`VOID` and `ABSENT` are literal strings. Collections preserve multiplicity. Top-level: `records`, `declaration_migrations`, `boundaries`, `coverage_status`, `gate_disposition`, `assessment_status`, `configuration_status`, `base_commit`, `head_commit`, `merge_base`, `history` and `unresolved_fields`.

`records` is chronological/topological, parent-specific, limited to candidate commits not reachable from base. Full reachable history is acquired for origins; preparation-root creation is not an extra candidate transition. Every record contains the section 4–5 envelope. `previous_assignment_location`/`new_assignment_location` are lists of locations, or ABSENT/VOID. A location has `repository`, `revision`, `path`, `blob`, `structural_locator`, `lines: [first,last]`. `previous_semantic_reference`/`new_semantic_reference` are lists of **raw strings**, or ABSENT/VOID. Full semantic extraction evidence (raw, canonical, rule, rule_version, normalizations) is separately retained in each entry of `previous_bindings`/`new_bindings`. Counts are `counts_before`, `counts_after`, `added_occurrences`, `removed_occurrences`, `signed_difference`, `permitted_cardinality`; added/removed use `occurrence_accounting: RAW_DIFF_ASSIGNMENT_MATCHES` (rename disabled by default). Complete binding changes are separate. `coverage_status` has `before`, `after`, `semantics`, `history`, `authorization`.

History fields: `original_assignment_commit` is explicitly **identifier-lifetime** origin (VOID if not uniquely proven); `earliest_observed_assignment_commit`, `current_episode_origin`, `origin_evidence`, `episodes`, `retirement_boundaries`, `history_boundary`. `candidate_pairings` lists all full binding pairings; `selected_pairing` is VOID for ambiguity. Merge records include `merge_parents`, `inherited`, `novel_merge_creation`, `new_merge_result_creations`, and all parent evidence; a parent-relative inherited CREATE is retained as such but not charged as a novel CREATE. `claims` preserves full raw reference artifacts and immutable anchors (along with demonstrable assignment-origin evidence); `precedence_resolution` remains VOID, without a timestamp winner.

A missing declaration or absent assignment pattern produces `configuration_status: NOT_CONFIGURED`, `assessment_status: NOT_CONFIGURED`, `gate_disposition: VOID`, `merge_blocking_policy: VOID`; it must never be mapped to PASS. Malformed declarations are HOLD/NOT_ASSESSED. Candidate declaration changes appear in `declaration_migrations` and make the summary HOLD; the pinned base declaration remains operative.

## External verifier callback

The callback receives one dict with exact scope keys `repository`, `namespace`, `identifier`, `previous`, `new`, `operation`, `revision`, plus `authorization_references` (Git pointers only). `previous` and `new` are ABSENT/VOID or lists of `{path, structural_locator, semantic_reference}` with raw semantic strings. Return a dict:

```json
{
  "reference": "independent-reference",
  "acquisition_status": "AVAILABLE",
  "issuer": "fictional-independent-issuer",
  "authority": "VERIFIED",
  "trust_root": "operator-provisioned-root",
  "integrity": "VERIFIED",
  "validity": "VALID",
  "decision": "ALLOW",
  "scope": {
    "repository": "fixture://...", "namespace": "...", "identifier": "X-001",
    "previous": [{"path":"active/a.txt","structural_locator":"slot-a","semantic_reference":"R-A"}],
    "new": [{"path":"active/a.txt","structural_locator":"slot-a","semantic_reference":"R-B"}],
    "operation":"REASSIGN", "revision":"actual-full-sha"
  }
}
```

`authority`, `integrity`, `validity` are explicit verifier outcomes, not supplied by Git. All required trust evidence and all scope keys must match for VERIFIED. A trusted scope mismatch is INVALID_SCOPE; a trusted matching DENY is EXPLICITLY_DENIED. Missing or unavailable source is VOID, never denial. Response is retained losslessly as `authorization_evidence`. Candidate data cannot load a callback. Missing callback still retains Git pointers/trailers strictly as untrusted evidence.

The declaration grammar is exactly INTEGRATION_CONTRACT.md: JSON schema_version `'1'`, version/provenance, namespaces list and declared regexes/groups/scopes/policies. Explicit empty normalizations selects literal identity; unknown normalizations cannot pass. Missing semantic rule is semantic VOID; absent assignment pattern is NOT_CONFIGURED. Evidence fault map can only remove evidence per contract.

## Legacy compatibility clarification

Existing `--id-assign-regex` checks remain the legacy-count channel. They do not configure the new declaration-based evidence instrument. `check()` will explicitly report the assignment-evidence channel as NOT_CONFIGURED without an explicit declaration, even when the legacy count gate is PASS; its independent merge-blocking policy remains VOID. The original eleven selftest predicates are unchanged. Parent has provisioned genuine Python 3.8.20 for compatibility validation.

## Implementation availability (2026-12-02 14:30 -06:00)

The callable API and declared layout above are now implemented in the permitted root repository tool. Harness integration can import it now. `check` appends optional keywords `assignment_declaration`, `assignment_head`, `assignment_report`, `repository`, `authorization_provider`, `evidence_overrides`, `rename_threshold`. Unknown-pattern namespaces emit a VOID-identifier placeholder record with NOT_CONFIGURED rather than invented counts. `configuration_status` is CONFIGURED, NOT_CONFIGURED, PARTIAL, UNAVAILABLE or MALFORMED; `gate_disposition` remains separately PASS/HOLD/VOID. Initial implementation is under active validation; frozen expectations have not been edited.

## Harness coordination replies (14:32 -06:00)

Yes: previous/new scope is a multiplicity-preserving collection of `{path, structural_locator, semantic_reference}` (or ABSENT/VOID), with literal raw semantics. Yes: F13/F14/F16 can obtain their reference solely from the independently provisioned callback response; an in-Git pointer is not required and is not authority. The callback receives a deep copy and its JSON-serializable response is retained as `authorization_evidence.verifier_response`. Failure/unavailability remains VOID.

The implementation compiles and passes all original eleven checks on both system Python and genuine Python 3.8.20. An independent temporary generic-grammar test using `W/42`, `entry=`, `key=`, `target=` also passed relocation, reassignment, external allow, blob-loss, retirement/reuse, deterministic repeat and frozen-record round-trip assertions. These are smoke checks, not a claim of frozen-suite acceptance.

F23 naturally uses `--unified=0` complete Git diff diagnostics; no diff is used as parent state. F24 can call `rename_threshold=100`. Baseline raw diagnostics disable rename discovery as C01 requires; semantic duplication does not require a Git copy hint. The instrument will preserve exact-blob complete-state copy candidates as separately labelled discovery evidence (not proof of causal copying), without creating an injection channel or changing assignment totals.

## Copy discovery and coverage update (14:36 -06:00)

`raw_diff_evidence` now preserves `complete_state_file_copy_candidates` / `complete_state_file_rename_candidates`, anchored by both actual tree/blob identities. When an exact-blob retained-source copy candidate exists, it additionally acquires genuine local Git `diff --find-copies=100% --find-copies-harder --diff-filter=C` diagnostics in `git_copy_discovery.{patch,name_status}`. This is a separate diagnostic channel: `affects_assignment_accounting: false`. Baseline raw assignment accounting remains `--no-renames`; neither a C100 hint nor an identical blob is treated as authoritative semantic continuity or causal copying proof. No caller-provided synthetic diff injection was added.

Additional generic microchecks passed for two-parent inherited creation (both parent records, zero novel merge creations), all two-way ambiguous pairings, missing semantic extraction with preserved counts/origin, declaration mutation assessed using pinned old rules, independently trusted wrong-operation scope, and literal raw referent `VOID` distinguished from unavailable evidence via semantic extraction_status.

Full local ref object IDs are snapshotted before traversal. All locally reachable commit ancestry is acquired from those pinned object IDs plus pinned base/head; output candidate records remain restricted to head-not-base. `historical_origins` exposes other ancestry-specific observed origins without choosing a cross-branch precedence winner. No recovery or cross-repository policy is inferred.

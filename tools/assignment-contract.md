# WO-M3 assignment assessor interface (v1)

This is an implementation interface and synthetic-fixture contract, **not a real repository policy declaration**. No production patterns, paths, statement fields or declarations are supplied. `ASSIGNMENT_DECLARATIONS.json` is merely the default discoverable path; `declaration_path` and `--assignment-declarations` override it. Nothing creates that file. Python 3.8+, standard library and read-only local Git only. Frozen expectations are not implementation inputs.

## Callable API

```python
assess_assignments(repo, base, head='HEAD',
                   declaration_path='ASSIGNMENT_DECLARATIONS.json',
                   repository=None, rename_threshold='50%')
```

`repo` is the local Git directory. `base` and `head` are resolved to full commit SHAs. `repository` optionally supplies the exact repository identity; otherwise the declaration's `repository` is used (or the local directory basename if unconfigured). `rename_threshold` is recorded discovery metadata only; matching never relies on Git rename similarity. No network, fetch, commits or worktree changes occur in this API. The trusted declaration is always acquired from **base tip**, not merge-base or candidate head. All head ancestry is acquired for origin reconstruction; in-range records cover `base..head` in topological chronological order, each actual parent separately. Baseline history contributes origins, not new gate violations.

## Declaration JSON

Required top-level fields: `schema_version: 1`, nonempty `version`, `repository`, `provenance` (nonempty object), and `namespaces` (list). Optional `authorities` and `approvals` are described below. Duplicate namespace names and malformed rules HOLD. Unknown keys are retained as declaration evidence, not interpreted as policy. Relative Git paths only; explicit glob patterns use Python `fnmatchcase` (a trailing `/` includes its descendants). Explicit `paths` and `exclusions` are mandatory for assignment and reference scopes; exclusion is never guessed from a filename.

A fictional JSON adapter declaration:

```json
{
  "schema_version": 1,
  "version": "fixture-v1",
  "repository": "fixture/repo",
  "provenance": {"Agent": "synthetic owner", "request": "synthetic fixture"},
  "namespaces": [{
    "namespace": "X",
    "version": "1",
    "kind": "IDENTIFIER",
    "paths": ["active/"],
    "exclusions": ["archive/", "examples/", "labels/"],
    "identifier_pattern": "[A-Za-z]+-[0-9]+",
    "permitted_cardinality": 1,
    "normalization": ["NFC", "trim"],
    "historical_retention": {"scope": "all", "identifier_reuse": "forbidden"},
    "assignment": {
      "adapter": "json",
      "records_pointer": "/records",
      "identifier_field": "id",
      "structural_rule": {"field": "locator"},
      "statement_field": "statement",
      "metadata_fields": ["status", "dated_note", "other_metadata"]
    },
    "references": {
      "paths": ["*"], "exclusions": [],
      "pattern": "([A-Za-z]+-[0-9]+)", "identifier_group": 1
    },
    "authorization_requirements": {"CREATE": true, "DELETE": true}
  }],
  "approvals": {"paths": ["approvals/"], "exclusions": []},
  "authorities": [{
    "authority_id": "fixture-owner",
    "path": "authority/owner.json",
    "sha256": "<SHA256 of exact UTF-8 BASE blob bytes>"
  }]
}
```

`records_pointer` is a JSON Pointer (RFC 6901); empty string selects the root. The selected value is a list of record objects or a single record object. JSON field rules are direct field names or JSON Pointers beginning `/`. `structural_rule` is either `{"field":"locator"}` or `{"identifier_prefix":"record:"}`. The latter appends the literal normalized identifier. Neither array index nor line number is a location identity. JSON locations include the pointer as extraction evidence, but identity is path plus declared structural locator. JSON line ranges may cover the full blob (accurate conservative bounds), not an invented record line.

Regex adapter replaces `assignment` with:

```json
{
  "adapter": "regex",
  "pattern": "(?P<id>[A-Za-z]+-[0-9]+)\\|(?P<locator>[^|\\n]+)\\|(?P<statement>[^\\n]*)",
  "flags": ["MULTILINE"],
  "identifier_group": "id",
  "structural_rule": {"group": "locator"},
  "statement_group": "statement",
  "metadata_groups": []
}
```

Capture selectors are group names or integers, including 0. `flags` permits `MULTILINE`, `DOTALL`, `IGNORECASE`, `VERBOSE`, `ASCII`; these affect extraction only, never identifier equivalence. A multiline record pattern must capture the **entire** declared statement. `structural_rule: {"identifier_prefix":"record:"}` is also allowed. Reference patterns have their own flags/capture and are never assignments. Missing `assignment` (or missing regex `pattern`) yields namespace `NOT_CONFIGURED`; a missing statement extraction rule yields acquired counts/locations but semantic `VOID`, PARTIAL, NOT_ASSESSED, HOLD. Invalid extraction, nonstring ID/statement, absent locator or invalid JSON is missing evidence, never a zero count.

A `kind: "LABEL"` namespace has `version`, `references`, `paths`, `exclusions`, `identifier_pattern`, `normalization`, `historical_retention`, and optional empty `authorization_requirements`. It **must not declare assignment extraction**. It returns REFERENCE_ONLY records with zero assignment counts, never assignment multiplicity violations. Different namespaces remain independent.

Only identifier NFC+surrounding trim is allowed; identifier case, prefix and zero padding are preserved literally. For a declaration, `normalization` must be exactly `["NFC", "trim"]`. Statement evidence preserves `raw`; `canonical = NFC(raw).strip()`; `sha256` is SHA256 of canonical UTF-8. No internal whitespace collapse, case folding, prose interpretation or timestamp adjudication. A normalization-only statement change is NO_CHANGE; explicit metadata-field/group changes are METADATA_CHANGE. Unspecified record fields are retained in raw record evidence but never inferred to be statements or policy.

CREATE and DELETE approval requirements are **explicit booleans** in `authorization_requirements`; omitting either does not supply an owner default: that operation has unresolved permission policy and HOLD. REASSIGN and RELOCATE_AND_REASSIGN always require approval. RELOCATE, NO_CHANGE, METADATA_CHANGE and REFERENCE_ONLY do not require approval. Cardinality is fixed at exactly one active occurrence; absence before creation/after retirement is legal. Retired identifiers cannot be reused even for the same statement. Near-duplicate comparison occurs within a namespace against active **and historical retired IDs**: case-insensitive spelling, numeric-component leading zeros, and alternate display-prefix spellings with an equal numeric suffix are suspicious, not identifier equality. Findings preserve both literals and never combine their counts.

### Explicit precedence claim extraction (optional)

JSON assignment rules may declare `claim_fields: ["claim", "claimed_date"]`; regex rules may declare `claim_groups: ["claim", "claimed_date"]`. Optional namespace `claims` declares an independent scoped regex adapter: `paths`, `exclusions`, `pattern`, `identifier_group`, `claim_groups`, and optional `flags`. These are documentary evidence, including excluded historical documents. Raw declared claim fields/groups and pinned provenance are retained in record `precedence_claims` and global history `claims`. No arbitrary prose inference, no ordering claims by a claimed date, and no authority conferred by a claim.

### History evidence (optional)

`history: {"required_commits": ["<full SHA>"]}` at top level declares independently known origin/trigger commits whose absence makes history PARTIAL. If unavailable, the original origin is VOID even when rewritten local history appears to start at a new root. Git shallow boundaries and unavailable trees/blobs always reduce coverage. Rewritten history cannot be diagnosed without such declared/pinned evidence; the assessor reports the available complete Git graph, not undocumented external origins.

## Authority and approval schema

Authority trust comes exclusively from the BASE declaration. Each `authorities` entry pins `authority_id`, a BASE blob `path`, and exact-byte `sha256`. The pinned JSON authority artifact is:

```json
{
  "authority_id": "fixture-owner", "authorized": true,
  "repository": "fixture/repo", "namespaces": ["X"],
  "operations": ["CREATE", "DELETE", "REASSIGN", "RELOCATE_AND_REASSIGN"]
}
```

This is the repository's explicit trusted delegation, not proof derived from authorship, a trailer or candidate declaration. A declaration authority can instead name `dependency` (any nonempty string) to represent an unavailable nonlocal verification dependency: the local-only assessor preserves it and reports authorization_authority VOID, PARTIAL, NOT_ASSESSED, HOLD. No external service is invoked.

Approval files selected by `approvals.paths/exclusions` contain a single approval object, a list of approvals, or `{"approvals": [...]}`. Approval artifacts are read from committed states reachable from HEAD, including subsequently committed approvals; they must contain exact full-SHA scope. Fixtures should first commit the transition, then commit its approval artifact to avoid self-referential commit SHAs. Missing/incomplete approvals are VOID, not denial. Approval records:

```json
{
  "schema_version": 1,
  "approval_id": "fixture-approval-1",
  "authority_id": "fixture-owner",
  "decision": "APPROVED",
  "date": "2026-12-02",
  "scope": {
    "repository": "fixture/repo", "namespace": "X", "identifier": "X-001",
    "previous_binding": [{"path": "active/a.txt", "structural_locator": "record:X-001", "statement_sha256": "<canonical digest>"}],
    "new_binding": [{"path": "active/a.txt", "structural_locator": "record:X-001", "statement_sha256": "<canonical digest>"}],
    "operation": "REASSIGN",
    "revision_range": ["<first transition full SHA>", "<last transition full SHA>"]
  },
  "provenance": {
    "Agent": "fixture agent", "Operator": "fixture operator", "Model": "self-reported fixture model",
    "Relayed-from": "fixture owner", "request": "the request this approval answers"
  },
  "reasoning": {
    "OBSERVED": "fixture observation", "DERIVED": "fixture derivation", "PROPOSED": "fixture proposal",
    "why_old_binding_no_longer_holds": "fixture reasoning", "falsifier": "fixture falsifier"
  },
  "trigger_commit": "<full SHA>",
  "chain": ["<full SHA>", "<trigger full SHA>"]
}
```

`previous_binding`/`new_binding` are ordered canonical binding lists, sorted by `(path, structural_locator, statement_sha256)`, or literal `"ABSENT"`; never wildcard scope. Approval identifier must match literal NFC+trim identifier exactly. Scope fields must match the actual record exactly; a mismatching complete approval is INVALID_SCOPE and exposes `invalid_scope_fields`. `revision_range` is an **inclusive ancestor interval**, not the assessor's entire branch range: every transition in that interval must have exactly the same namespace, identifier, operation, old/new binding scope. A single transition uses `[SHA, SHA]`. Unrelated commits in the interval invalidate its scope; no broad range silently authorizes unrelated transitions. Full SHA strings are required (40 or 64 hex digits); all referenced commits must exist and be reachable from HEAD. Chain is nonempty, ends at `trigger_commit`, and each next element must be an ancestor of its predecessor. The trigger must be an ancestor of the transition; the committed approval carrier must be at/after the authorized transition and chain head. Dates must be ISO calendar dates (or ISO datetimes) and not later than the carrier's committer date; dates are validity checks, not historical precedence adjudication. `decision: "DENIED"` uses the same complete schema and authority checks, then yields EXPLICITLY_DENIED. Matching denial takes precedence over approval. Incomplete evidence does not become INVALID_SCOPE just because unrelated fields differ. Commit trailers are preserved as assertions where present and never evaluated as authority.

## Return semantics

Top-level JSON-serializable keys: `record_schema_version` (`"1.0"`), `repository`, `base_tip`, `head`, `merge_base` (full SHA or VOID), `configuration_status`, `coverage_status`, `assessment_status`, `gate_disposition`, `blocking`, `declarations`, `declaration_migration`, ordered `records`, `history`, `unresolved_fields`, `findings`. Additional assessor/date/acquisition metadata is permitted.

Every record has `namespace`, `identifier`, `parent_commit`, `transition_commit`, `previous_assignment_location`, `new_assignment_location`, `previous_semantic_reference`, `new_semantic_reference`, `counts_before`, `counts_after`, `added_occurrences`, `removed_occurrences`, `signed_difference`, `permitted_cardinality`, `operation`, `authorization_reference`, `authorization_status`, `original_assignment_commit`, `earliest_observed_assignment_commit`, `history_boundary`, `coverage_status`, `assessment_status`, `gate_disposition`, `findings`, `candidate_pairings`, `evidence_references`. Extra fields include `first_identifier_assignment_commit`, `unresolved_fields`, `precedence_claims`, `invalid_scope_fields`, `authorization_required`, `introduced_by_merge_result`, and inherited-merge evidence. Location values are lists of pinned repository/revision/path/blob/structural-locator/line-range objects, ABSENT (complete search found none), or VOID (acquisition unavailable). Semantic values are lists of `{raw, canonical, sha256, extraction_rule, declaration_version}` objects, ABSENT or VOID. Counts preserve signed and zero-net differences. Added/removed counts compare canonical binding multisets (path+locator+canonical statement), so metadata/line/raw-normalization-only changes add/remove zero occurrences.

`history` contains `boundary`, `identifiers` (first origin, all demonstrable episodes with origin and retirement, earliest observed origin), and `claims` with source provenance. Records also pin their episode origin. NO_CHANGE/reference records are retained even when bindings are unchanged, including merge-parent projections. No assignments/pattern configuration still emits at least one useful VOID record, with NOT_CONFIGURED and nonblocking, never a fake PASS. Partial acquisition emits VOID records and never infers ABSENT or zero. Missing historical origin may leave immediate operation known (e.g. RELOCATE), while origin is VOID and assessment NOT_ASSESSED.

Structure, permission and coverage are independent. AMBIGUOUS_TRANSITION preserves all candidate pairings (bounded reporting with explicit truncation if necessary), and cardinality is an **additional** finding, never its replacement. Complete structural acquisition with absent approval stays ASSESSED/COMPLETE but HOLD; missing authority dependency is PARTIAL/NOT_ASSESSED/HOLD. Declaration content changes at any in-range commit are assessed using the old BASE declaration and always add HOLD with `separate_review_required: true`. A transient change restored at HEAD remains detected. Physical relocation retains episode origin; retirement then CREATE resets episode origin while retaining first identifier origin and yields FORBIDDEN_IDENTIFIER_REUSE. Parent states are never summed at merges. Inherited creation is retained as a parent-relative projection but is not a second origin or a newly introduced merge violation.

`check()` retains `(holds, notes)`. With a discovered declaration it applies this assessment as G4. Without a declaration it keeps the original regex compatibility checks verbatim, adds explicit `G4_NOT_CONFIGURED` semantic notes and no new unconfigured blocks. `--assignment-json FILE` writes the API result; `--assignment-declarations PATH` selects the BASE artifact. These flags do not make declarations or approve anything. Original selftest and legacy fixtures remain unchanged.

## Implementation clarifications (before fixture execution)

The source exports exactly the API above. `check()` additionally accepts keyword-only-by-convention optional arguments `assignment_declarations` and `assignment_json` appended to its existing signature; existing positional callers remain valid. The tool's ordinary fetch no longer uses `--depth 200`; it does not automatically unshallow clones. Assessor Git commands disable lazy fetch and replacement objects and disallow transport protocols. Replacement refs, grafts, declared missing origin commits, shallow boundaries and unavailable required states produce partial coverage. The partial-graph fallback acquires known actual parent edges and child blobs rather than inventing an empty unavailable parent.

`findings` entries are either stable code strings or objects with `code` and evidence/detail fields. Near-duplicate records retain their literal structural `operation`; a newly introduced near-duplicate additionally emits top-level `operation: "NEAR_DUPLICATE"` and `structural_operations`, plus top-level finding objects containing both literal IDs, dimension, namespace and transition SHA. This is a supplementary policy projection, not a merger of identifier states. Historical comparisons include retired IDs. Current multiplicity violations and near-duplicates HOLD even if already present at BASE; there is no owner-authorized baseline exemption. A multiplicity reduction restoring the resulting count to one may pass while preserving the earlier violation as evidence. Inherited merge projections do not create a second origin or require a second creation approval, but cannot waive a current cardinality, near-duplicate or pairing violation.

Record extras `previous_raw_records`, `new_raw_records`, `previous_record_metadata`, and `new_record_metadata` preserve full adapter record evidence separately from authoritative statement extraction. Missing statement *values* as well as missing extraction rules preserve acquired ID/location counts but make semantics VOID. `original_assignment_candidates` preserves demonstrated candidates for ambiguous pairing; a unique paired origin is never selected. Coverage can remain COMPLETE/ASSESSED for a fully acquired but ambiguous transition, which still HOLDs.

When the range is empty, configured namespaces may produce explicitly tagged `record_kind: "SNAPSHOT"` self-transition records at HEAD; these are not history events. Empty namespace lists and absent assignment patterns produce useful NOT_CONFIGURED placeholders instead of a fictitious successful assessment. Empty LABEL placeholders do not supply assignment configuration: F21 was measured as a false PASS with such a placeholder, then corrected without modifying frozen expectations. Declaration migrations mark affected child records HOLD as well as the global gate; restored declarations do not erase the earlier migration.

Approval candidate carriers must be newly committed at/after the assessed transition. Earlier inherited approval blobs are not new wrong-scope approvals and cannot authorize future events. Range validation ignores retained NO_CHANGE/REFERENCE_ONLY projections of otherwise unchanged IDs; every substantive assignment transition in the inclusive interval must match the assessed transition's exact binding scope. A complete approval with a wrong identifier therefore reports `invalid_scope_fields: ["identifier"]`, not an artificial extra range defect. Schema versions must be JSON integer `1` (not booleans). Dates use dashed ISO calendar form for consistent Python 3.8+ parsing.

Only the original `--selftest` is run by this implementation owner. The independent runner owns new frozen-case execution; no new scenario results are consumed here. The original selftest, original legacy G4 body and unrelated G3/G5 bodies are preserved verbatim.

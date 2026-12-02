# Declared assignment evidence in agent_preflight

License: CC0. WO-M3 implements the proposed WO-G1 evidence mechanism. It does not adopt assignment policies for this repository. The [frozen contract](../audit/wo-m3/FIXTURE_CONTRACT.md), [integration choices](../audit/wo-m3/INTEGRATION_CONTRACT.md) and [verbatim design](../audit/wo-m3/WO-G1_DESIGN_GPT-6.2.txt) are available for reconstruction. See the [work-order evidence](../audit/wo-m3/README.md) for exact revisions, tests and limitations.

## Opt in explicitly

The ordinary preflight invocation and existing reference/count checks remain available. A declaration is not searched for by filename, and no real declaration is installed by this change. Only when an independently established declaration exists should the operator supply its repository-relative path:

```sh
python3 tools/agent_preflight.py . --base main \
  --assignment-declaration path/explicitly-chosen-by-operator.json \
  --assignment-report /tmp/assignment-evidence.json
```

The tool resolves full revisions and reads that path from the trusted base revision. A candidate change to the declaration is separately held; it cannot hide assignments by changing its own assessment pattern. Missing declaration or missing assignment pattern is NOT_CONFIGURED. Malformed declarations hold. NOT_CONFIGURED is not PASS, but whether it independently blocks merging remains an unresolved owner policy.

`--assignment-report` is an explicit output-file request. Other acquisition is read-only apart from the existing optional Git fetch. Neither the tool nor its tests commits, pushes, approves or merges real repository changes.

## Separate evidence channels

Records retain complete before/after assignment collections and total multiplicities, raw semantic fields with the declared extraction rule/version, full revision/path/blob/structural/line anchors, signed deltas, chronological parent-specific transitions, origin and episode boundaries, authorization and gate/assessment separately. A reference is not an assignment. A location is not a referent. A count is not a permission.

Complete blobs, not only changed lines, establish assignment state. Added/removed occurrence diagnostics explicitly identify their raw-diff basis; they do not replace complete totals. Zero-net reassignment and delete/recreate histories remain observable. Unrelated line shifts do not establish relocation. Ambiguous pairings are not resolved by a minimum-change heuristic. Merge inheritance is distinguished from a newly introduced creation.

Blob availability is also acquired when an assignment pattern is absent: `blob_acquisition` retains the declared-scope revision/path/blob read manifest, and `coverage_status.blobs` reports that channel independently. A complete blob channel does not configure identifiers, semantics, locations or authority. Active assignment records in an independently declared peer namespace are not manufactured into reference changes in this namespace; ordinary references and excluded historical quotations remain reference evidence.

VOID means required evidence is unavailable or indeterminate; ABSENT means known absence under complete coverage. An unavailable parent is not an empty parent. Earliest observed is not proven original. Missing approval is not explicit denial. A HOLD merge disposition and NOT_ASSESSED assessment are independent fields.

## Declaration and authorization boundaries

The declaration wire grammar is documented in the frozen integration contract. Extraction uses declared regular expressions on full record content; it never executes declaration code, uses fuzzy/LLM equivalence, or infers authoritative fields from prose. Unsupported or absent policy is not silently filled in.

The Python API supports an explicitly caller-provisioned authorization verifier. The caller is responsible for independent trust bootstrap, source integrity, authority and validity. Git content, author identity, commit trailers, candidate-controlled configuration and self-asserted approval cannot provision that verifier. A verified response must cover repository, namespace, literal ID, before/after bindings, operation and full transition revision. Wrong applicable scope is INVALID_SCOPE; independently established matching denial is EXPLICITLY_DENIED; missing/unavailable/unverifiable evidence is VOID.

If the observed previous/new bindings or operation are unknown, receipt applicability remains VOID. The independently acquired verifier artifact is preserved, but comparing its concrete scope against an unknown observation cannot establish a wrong-scope finding.

No production authorization backend, network service, credential or authority list ships with WO-M3. The command-line interface does not trust an in-tree approval JSON. The synthetic tests inject only fictional independently provisioned authority outside each candidate repository. Their trust material and declarations cannot authorize real work.

## Reproduce the synthetic suite

The harness and exact invocation are recorded in the work-order README. It builds isolated Git repositories from the committed expectation data, binds symbolic fixture labels to full commit/blob IDs, and reports the 35 fixtures and eight metamorphic groups with assertion-level failures. The old routine selftest remains:

```sh
python3 tools/agent_preflight.py --selftest
```

Successful process exit does not settle any section 15 policy or substitute for independent review. Draft PRs remain open for owner/GPT review; no automatic merge is part of this work.

# Work orders, 2026-12-02 dispatch

| file | agent |
|---|---|
| [WO-M2a_exit-code-consumers.md](WO-M2a_exit-code-consumers.md) | Manus 2 |
| [WO-M2b_taf99-fresh-prereg.md](WO-M2b_taf99-fresh-prereg.md) | Manus 2 (after WO-M2a) |
| [WO-P1a_gh-failure-fixtures.md](WO-P1a_gh-failure-fixtures.md) | Perplexity 1 |
| [WO-P1b_factor-isolation.md](WO-P1b_factor-isolation.md) | Perplexity 1 |
| [WO-P1c_c3s-bulletin.md](WO-P1c_c3s-bulletin.md) | Perplexity 1 (when C3S publishes, expected first week of December) |
| [WO-P2_test-discovery-ledger.md](WO-P2_test-discovery-ledger.md) | Perplexity 2 (after #43 DERIVED_OK) |
| [WO-G1_assignment-record-spec.md](WO-G1_assignment-record-spec.md) | GPT |

Also dispatched by paste only (no repo access): Kimi (literature for SIM-MG-001..003), Grok and DeepSeek (SIM-AUD-005 arm E01, README-only readers; answer key committed beforehand in the private register, sha256 d3cf58a2...4c5c4d). Already running: Manus 1 on WO-A2; Perplexity 2 on #43 DERIVED_OK.

## WO-M3 (Manus): implement WO-G1 design

Design record, verbatim from GPT-6.2 (relayed by the owner): `WO-G1_DESIGN_GPT-6.2.txt`, sha256 `a5467b88c4f690cde08a2d8f1da4cd60f7d6483754957f1676a2c00cc7b398d6`.
Implement in `tools/agent_preflight.py` (identical in JinnZ2, Simulators, AI-Consciousness-Sensors, method-layer) per its sections 8-14; freeze the fixture expectations (G1-F01..F35 plus section 13) in a commit BEFORE the implementation commit. Every policy in its section 15 stays VOID until the owner decides it; do not supply defaults. Existing selftest (11 checks after routine v0.3) must stay green. Draft PRs only; GPT reads the fixture results blind afterward.

### WO-M3 policy decisions (GPT section 15), 2026-12-02

Decided by the repos' existing behaviour (Claude, reasoning shown in chat): NOT_CONFIGURED does not block merging but stays visible in the gates line; no cross-repo shared namespace unless declared; no historical identifier reuse (ids are permanent); declarations live in each repo, read from the base revision; relocation is recorded, not blocked (reassignment is the risky operation).

Decided by the owner ("A dated approval with clear chain of provenance and reasoning", 2026-12-02): a reassignment is authorized by a dated approval record committed in the repo, never by a commit trailer alone. Required fields: date; scope (repo, namespace, identifier, previous binding, new binding, operation, revision range); provenance (Agent, Operator, Model self-report, Relayed-from, the request it answers); reasoning block (OBSERVED / DERIVED / PROPOSED, why the old binding no longer holds, falsifier); chain (full SHAs back to its trigger). authorization_status: VERIFIED (complete, scope matches exactly), INVALID_SCOPE, VOID (absent or incomplete -> HOLD), EXPLICITLY_DENIED.

Still open (owner): which namespaces permit more than one active assignment; which semantic field is the referent per repo; which normalizations preserve meaning. Until decided: VOID.

### WO-M3 remaining policies, decided by evidence + strictest standard (owner rule, 2026-12-02)

Owner rule: evidence, science and physics decide; where evidence is in doubt, the most stringent engineering standard available decides, for clarity to AI.

- Cardinality: exactly ONE active assignment per identifier per namespace, in every namespace. Basis: DOI Handbook (one and only one referent per name, enforced), IVOA Identifiers (MUST NOT refer to two resources at any instant; SHOULD NOT be reused). Group/tag strings that legitimately repeat are not identifiers: a repo declares them as a LABEL namespace, matched as references, never assignments.
- Referent: the full content of the assigned record's declared statement field, content-hashed (sha256). The repo's own revision path (a status field changed, a dated note appended, the original text kept) is METADATA_CHANGE. Any other change to the hashed statement is REASSIGN and needs an approval record. Basis: IVOA allows the description to change while the identifier keeps its resource; the JinnZ2 convention keeps a superseded claim's id and adds a status (RESEARCH_RENDER, chain-position-detectability). Until a repo declares its statement field: VOID.
- Normalization: none beyond Unicode NFC and trimming surrounding whitespace. Case, prefix and zero-padding are NOT equivalent. Two identifiers that differ only by case, prefix or padding are a NEAR_DUPLICATE and HOLD (neither silently equal nor silently distinct). Basis: strictest of the observed options; DOI compares case-insensitively and drops the display prefix, which hides collisions an AI reader would not notice.

## K1 returned (Kimi K3, operator: Kimi app)

`K1_RETURN_Kimi-K3.txt`, verbatim, sha256 `dd0807c8ebda855e9415687aeea008329b82ef0cf2d4ca2b388281223c34a5fd`. 17 sources across SIM-MG-001..003, read-status flagged per source; gaps listed, not filled. Memo is dated 2026-12-03 by Kimi while the owner's clock read 2026-12-02 14:22 CST (20:22Z): recorded as stated.

## WO-G2 (GPT): SIM-MG-001..003 instrument specs from K1

Design only. For each of SIM-MG-001..003: the instrument's inputs, outputs (separate channels, no composite), known-answer fixtures built on the K1 sources that carry measurements (MG-001: Global Carbon Budget 2023 budget imbalance as a real unattributed residual; MG-002: Felsenstein n-1 contrasts and Maas eliminatio codicum descriptorum as independence-counting rules, Roediger 2014 serial vs repeated reproduction; MG-003: Paine 1966 removal with control, Bertalanffy equifinality, Beven 2006), null and metamorphic checks, and what each K1 source does NOT establish (read-status as Kimi recorded it). Sources marked abstract-only or not-read may shape a fixture only as PROPOSED.

## WO-G2 returned (GPT-6.2), 2026-12-02 ~14:34 CST

Filed verbatim as `WO-G2_DESIGN_GPT-6.2.txt`
(sha256 `885a3818cc4f8ed1f9e89b9aa84b4a5140a0e1432b73d5691c3406b21ec84a51`, 60,368 bytes).
GPT independently re-hashed K1: match with `dd0807c8...a5fd`.

Checked by Claude (DERIVED, static): System B closed form `x0/sqrt(1+2 k3 x0^2 t)`,
dimensions of k1/k3/gamma/omega, Felsenstein 4 tips -> 3 contrasts, the rank-1 / nullity-2
reading of R = L + B + A. Not checked: any literature claim (GPT did not reread sources; neither did Claude).

Status: PROPOSED, design only. Next: WO-M4 (Manus).

## WO-M4 (Manus): implement SIM-MG-001..003 from WO-G2

- Home: JinnZ2/Simulators, new top-level folder `methodological-calibration/`
  (SIM-AUD-02 lives in Simulators; GPT section 10 left placement open; this fixes it).
- Order: commit 1 = fixtures + EXPECTED_RESULTS.json only (frozen, sha256 listed in the PR body);
  implementation in later commits. No edit to a frozen expectation without a versioned amendment file.
- Three separately invocable instruments; `common/` holds validation and serialization only, no score.
- Every fixture in WO-G2 sections 3.5, 4.6, 5.7, 7 appears in FIXTURE_MANIFEST.json, including the ones
  that end BLOCKED or NOT_EXECUTED.
- Stdlib only, no network. Source ledger copies Kimi's read status per entry; nothing marked
  abstract-only or not-read may back an OBSERVED fixture.
- Trailers per AGENT_ROUTINE v0.3 (Agent, Operator, Model, Session, Based-on, Scope, Not-checked).
  Draft PR, no merge.
- Blind review after: a different model reads fixtures + frozen expectations + raw runs before the
  implementer's summary (WO-G2 section 12).

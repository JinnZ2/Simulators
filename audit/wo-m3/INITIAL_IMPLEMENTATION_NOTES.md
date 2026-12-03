# WO-M3 implementation handoff

## Scope and provenance

Implemented only `/home/ubuntu/wo_m3_2026_12_02/repos/JinnZ2/tools/agent_preflight.py`. Shared wire coordination was written to the explicitly requested `/home/ubuntu/wo_m3_2026_12_02/API_NOTES.md`; this handoff is outside repositories. No source-repository commit, branch, push, mirror, PR, harness edit, frozen expectation edit, workflow edit, or real assignment declaration was made by this implementation subtask. Temporary isolated generic test repositories and the original selftest created their own test commits only. Parent-owned `DECLARATION_INVENTORY.md` and `FREEZE_MANIFEST.json` were observed untracked and left untouched.

Read `AGENT_ROUTINE.md`, `CLAUDE.md`, all frozen `audit/wo-m3` artifacts (including the complete 802-line design and full expectations), and subsequently the parent-created inventory/manifest. Starting HEAD was the supplied freeze `f4e4fb1e52cbaaed2905f95e0097e395b6439086`, branch `manus/preflight/wo-m3-assignment-records`.

## Implemented instrument

The public `audit_assignments(...)` signature matches the integration contract. It returns separate declaration configuration, acquisition coverage, structural classification, authorization, history, assessment, and disposition channels. It uses only stdlib and read-only local Git. Input base/head and local ref object IDs are pinned before traversal; no working-tree declaration or repository executable is loaded. Replace objects are disabled, known replacement/graft mechanisms and shallow/raw parent boundaries are exposed, and removal-only evidence overrides cannot provide content or authority.

Frozen dataclasses with JSON-compatible `to_dict`/`from_dict` cover locations, semantics, bindings and transition envelopes. The tool reconstructs full declared regex-bounded records and all in-scope file states, preserving duplicates, raw semantics, literal canonical values only under explicit empty normalizations, extraction rules/versions, full revision/path/blob/locator/line anchors, declared metadata, and known absence versus unavailable evidence. Literal semantic text `VOID` remains distinguishable from unavailable extraction through its list envelope and extraction status.

Complete before/after counts and signed differences are independent of raw diff diagnostics. Added/removed occurrences consistently use `RAW_DIFF_ASSIGNMENT_MATCHES`; complete binding changes remain separate. Rename discovery is disabled for baseline raw accounting; an explicit rename threshold affects diagnostics only. Exact-blob copy/rename candidates are separately anchored. For complete-state copy candidates the tool also acquires genuine Git C100 copy diagnostics in a separate, non-authoritative discovery channel; this does not alter baseline counts or semantic classification.

Candidate output is chronological/topological and parent-specific, not an endpoint collapse. All locally reachable ancestry is inspected for historical evidence, while candidate records remain head-not-base. Transient reassignments, restorations, retirement/recreation, namespace-qualified lifetime origin, observed-only earliest evidence, episode origins/binding evidence, and retirement boundaries remain distinct. All merge parents are preserved; inherited parent-relative CREATE is labelled inherited and is not charged as a novel merge creation. Conflicting merge bindings and incomparable demonstrated origins do not obtain an invented winning parent. Ambiguity retains all full or partial candidate pairings and all unmatched occurrences; occurrence order, fuzzy similarity and rename hints are not tie-breakers.

Reference/excluded artifacts are raw anchored claims, not active assignments or authority. Demonstrable assignment evidence and later assertions coexist with precedence resolution VOID. Printed or commit dates cannot select a winner.

Authorization is acquired only through an operator-supplied read-only callback. Its exact response is retained. Acquisition, issuer, independent authority, trust root, integrity, validity, decision, and every repository/namespace/identifier/before-binding/after-binding/operation/full-revision scope field are checked independently of Git assertions. Verified wrong scope is INVALID_SCOPE; trusted matching DENY is EXPLICITLY_DENIED; no or unverifiable source is VOID. Git pointers/trailers are retained only as assertions. The CLI never invents a verifier.

Declarations require an explicit caller/CLI path and are read from the pinned trusted base. Missing declaration/pattern is NOT_CONFIGURED with merge policy VOID; malformed regex/structure/duplicate JSON keys/unknown normalizations are HOLD. Candidate declaration mutations, including transient ones, are separately held and never replace the pinned declaration. No real section 15 policy was supplied.

`check` appends backward-compatible optional keywords; CLI adds `--assignment-declaration`, `--assignment-head`, `--assignment-report`. JSON report writing occurs only at an explicit output path. Legacy count checks remain, but notes label them an independent legacy-count channel and explicitly say advanced assignment evidence is NOT_CONFIGURED without a declaration. Existing workflow invocations do not silently opt in.

## Exact standard validation commands and results

Run from `/home/ubuntu/wo_m3_2026_12_02/repos/JinnZ2`:

```sh
PYTHONPYCACHEPREFIX=/tmp/wo-m3-pycache python3 -m py_compile tools/agent_preflight.py
python3 tools/agent_preflight.py --selftest
PYTHONPYCACHEPREFIX=/tmp/wo-m3-pycache-38 /home/ubuntu/.local/share/uv/python/cpython-3.8-linux-aarch64-gnu/bin/python3.8 -m py_compile tools/agent_preflight.py
PYTHONDONTWRITEBYTECODE=1 /home/ubuntu/.local/share/uv/python/cpython-3.8-linux-aarch64-gnu/bin/python3.8 tools/agent_preflight.py --selftest
git diff --check
```

Results: both compilation commands exit 0; both runtime selftests print exactly `selftest: 11 checks, 0 failed`; whitespace check exits 0 with no output. The old `selftest` function's AST was independently compared with the frozen HEAD and is identical. Original G1 and G3 source sections were compared byte-for-byte and are unchanged. G5 trailer logic was not modified.

Additional one-off generic tests used non-fixture IDs/regex grammars, not fixture-ID dispatch. Exact here-doc commands and their results are retained in tool-generated terminal transcripts:

- `/home/ubuntu/terminal_full_output/2026-12-02_20-31-14_859446_24715.txt`: genuine Python 3.8 generic grammar (`W/42`, `entry=`, `key=`, `target=`), relocation/reassignment, zero and negative signed differences, scoped independent allow, missing parent blob, retirement/reuse, deterministic repeated acquisition, frozen transition round-trip and absent declaration. Passed. The script's printed label says “16 assertions”; treat it as a smoke label, not a frozen-suite test count.
- `/home/ubuntu/terminal_full_output/2026-12-02_20-34-43_182873_24715.txt`: generic merge inheritance, both ambiguous bijections, missing semantic rule with independent counts/origin, old-rule declaration migration assessment, trusted wrong-operation scope, literal referent `VOID`. Passed.
- `/home/ubuntu/terminal_full_output/2026-12-02_20-36-41_103502_24715.txt`: diagnostic command covers genuine C100 evidence, rename-threshold invariance, real shallow boundary with unavailable ancestor object, strict malformed-versus-missing-pattern outcomes and CLI report output. Its first run reached the final CLI assertion and failed because the synthetic repository had an unborn HEAD (the unchanged legacy preflight expects a valid HEAD), not because an assignment assertion failed. The corrected rerun below changed only test setup and passed.

Exact corrected rerun command:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 - <<'PY'
from pathlib import Path
p=Path('/home/ubuntu/terminal_full_output/2026-12-02_20-36-41_103502_24715.txt')
rows=[line[4:] for line in p.read_text().splitlines() if line.startswith('#   ')]
assert rows[-1]=='PY'
source='\n'.join(rows[:-1]).replace(" report=pathlib.Path(d,'explicit-report.json');cli=", " g('update-ref','refs/heads/main',move)\n report=pathlib.Path(d,'explicit-report.json');cli=")
exec(compile(source,'<diagnostic-smoke-valid-head>','exec'))
PY
```

Result:

```text
diagnostic smoke: PASS; genuine C100, rename accounting invariance, real shallow history, strict declaration distinctions, explicit CLI report
source preservation: original 11-check selftest AST, G1 section, and G3 section unchanged
```

## Remaining limits / acceptance boundary

The independent frozen harness is owned by another agent; this subtask has not executed it, edited it, tuned expectations, or claimed all 35 fixtures/eight metamorphic invariants passed. Full assertion coverage and independent reproduction remain parent/harness work. Genuine copy diagnostics are independently acquired by the instrument; no arbitrary supplied-diff injection is accepted through the frozen API. That distinction is documented in API_NOTES for honest harness accounting.

Only explicit empty normalizations are supported; unknown normalizations hold rather than approximate. There is no fuzzy/prose semantic equivalence, cross-repository authority/namespace resolution, lost-object recovery authority, or declaration-migration waiver. A trusted-base argument and independently provisioned callback are external trust dependencies, not facts Git proves. An arbitrary historical rewrite without detectable local mechanisms requires the explicit operator incompleteness indication; Git alone cannot know vanished provenance.

All candidate pairings are enumerated without a heuristic or silent cap. Very large ambiguous multiplicities therefore have factorial output/time cost. Complete all-reachable-state scanning is correctness-oriented and has not been benchmarked on large repositories. Active assignment-bearing text must be UTF-8; declared symlinks/submodules/unavailable blobs are not followed or replaced and yield unavailable evidence. Out-of-scope non-UTF8 reference artifacts preserve bytes through surrogate escapes. Callbacks are synchronous and operator-owned; the tool does not launch or schedule services.

No source-repository merge or approval is authorized by these results. Parent still owns git integration, mirroring, PR provenance/reasoning, independent assertion coverage and G9/merge HOLD disposition.

## Final acquisition fingerprint (14:38 -06:00)

Final tool SHA-256: `43b9f10f6a8a04d1a816db0e8ecbd524a26e5bb4315580495d132d8079921af5`.

Frozen expectations SHA-256 remains `765944418c11b2578137a37b596bb4127d92e6cc9b6cdd618524e6222cce003d`. `git diff --name-only` prints only `tools/agent_preflight.py`; HEAD and branch remain the supplied freeze and `manus/preflight/wo-m3-assignment-records`. Final genuine Python 3.8 compilation and original eleven-check selftest again exit 0; `git diff --check` remains clean.

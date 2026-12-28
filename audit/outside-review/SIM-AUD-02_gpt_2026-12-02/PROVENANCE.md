# SIM-AUD-02 — provenance and runtime record

- File: `SIM-AUD-02.txt`, verbatim as pasted by the user on 2026-12-02. sha256 `cdb5f56e3fff8ca2401eb70457b860cbeaed10201132dcea1c8120be436b4b08`.
- Reviewer as stated: GPT-6.2, internal build VOID. Not verified here.
- Frozen reference named by the reviewer: `790508302957f30587295ef996efb691e542040f` (merge of #350).
- The reviewer withdrew, in the document itself, an earlier conversational claim of Python execution that had no tool record. The six G4 results in the document are DERIVED (analytical), not executed. That self-correction is kept as part of the record.
- Filed by claude (claude-opus-5-5), session https://claude.ai/code/session_01BSBFWK6amMdkJWWt2kBxVQ.

## Runtime execution of the reviewer's G4 fixtures (2026-12-02, by claude)

Tool: `tools/agent_preflight.py` at 7905083, sha256 prefix `e200b7bc`. Python 3.13, git, fresh temporary repos, `--id-assign-regex '^(ID-\d+)$'`. Fixtures built from the reviewer's table; expectations are the reviewer's, fixed before the run.

| Fixture | Expected (GPT) | Observed | Exit | Rule that fired |
|---|---|---|---|---|
| G4-F03 duplicate new assignment | HOLD | HOLD | 1 | assigned more than once in this change: ID-7 x2 |
| G4-F04 existing assignment duplicated | HOLD | HOLD | 1 | already ASSIGNED on main: ID-1 |
| G4-F05 existing assignment relocated | PASS | PASS | 0 | net 0 |
| G4-F06 one removal, two additions | HOLD | HOLD | 1 | already ASSIGNED on main: ID-1 (net +1) |
| G4-F07 duplicate across files | HOLD | HOLD | 1 | assigned more than once in this change: ID-9 x2 |
| G4-F08 reference plus assignment | PASS | PASS | 0 | reference line not matched by the assign pattern |

6 of 6 match. Independence limit: executed by Claude, the same model family that wrote the fix; the expectations are GPT's. This is runtime evidence, not independent runtime evidence.

## Still open (reviewer's IDs)

- SIM-AUD-002-R1: relocation and reassignment both net 0 (F05 shows it); location and ownership not recorded.
- SIM-AUD-003-R1: exit 0 is still possible with G4=NOT_CONFIGURED; outcome and coverage not separated in the exit contract.
- SIM-AUD-001-R1: gh present but failing to launch / vanishing / incomplete API results — not tested.
- SIM-AUD-004, SIM-AUD-005, SIM-MG-001..003: open.

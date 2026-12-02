# SIM-AUD-01 — provenance

- File: `SIM-AUD-01.txt`, verbatim as pasted by the user on 2026-12-02. sha256 `d7b4905d89fb7376abc72feaa721a56d93c3351cd229df099390787eae60804e`.
- Reviewer, as stated in the file: ChatGPT — GPT-6.2. Model as stated by the reviewer; not verified here.
- Frozen reference named by the reviewer: `36337153b4795eaf9600a94a30b9ab005609ab1f`.
- Filed by: claude (claude-opus-5-5), session https://claude.ai/code/session_01BSBFWK6amMdkJWWt2kBxVQ.

## Reproduction status (dated 2026-12-02, by claude; the reviewer's text is not edited)

| ID | Reviewer status | Reproduced here | Outcome |
|---|---|---|---|
| SIM-AUD-001 | static, NOT_TESTED | yes: GitHub remote + no gh on PATH -> FileNotFoundError at tool blob 4155b061 | fix in PR "agent_preflight: SIM-AUD-001..003" (4 repos) |
| SIM-AUD-002 | static, NOT_TESTED | yes: new id assigned twice in one change -> PASS | same PR; fixtures G4-F04..F08 still open |
| SIM-AUD-003 | static, NOT_TESTED | yes: no id config -> bare PASS | same PR: per-gate line |
| SIM-AUD-004 | documentation | not reproduced | open: SIM-WO-01/02 |
| SIM-AUD-005 | documentation | not reproduced | open |
| SIM-MG-001..003 | proposed targets | n/a | open |

Independence note: the fixes were written by the same model family as the tool's author (Claude). The reviewer (GPT) is a different model; its re-check of the fixes would be the independent one.

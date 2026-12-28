#!/usr/bin/env python3
"""WO-R2 (2026-12-03): CLAUDE.md catalogue-union invariants.

Owner order WO-R2 item 1 (message 2026-12-03 11:29 CST): keep every main
entry in place; insert the original #249 model-relay entry after main's
entries; both kept. The original PR's other two CLAUDE.md lines (the
optical-switching-constraint-chain and scope-audit-lab catalogue entries,
later in the file) were not in conflict and are part of the same union.

conflict-review/simulators-pr-249-20261202/check_preservation.py asserts
CLAUDE.md is byte-identical to main; that single assertion is superseded by
the owner's union decision and fails by design afterwards. This checker
verifies the union instead. Run from any directory. Exit 0 = union holds.
"""
import difflib
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
REVIEW = REPO / "conflict-review" / "simulators-pr-249-20261202"

FAIL = []


def check(name, ok):
    print(("PASS  " if ok else "FAIL  ") + name)
    if not ok:
        FAIL.append(name)


def git(*args):
    return subprocess.check_output(["git", "-C", str(REPO), *args]).decode()


def main() -> int:
    manifest = json.loads((REVIEW / "MANIFEST.json").read_text())
    main_sha = manifest["main_sha"]

    # the original #249 CLAUDE.md additions, verbatim from the archived diff
    diff_lines = (REVIEW / "evidence" / "original-catalogue-additions.diff").read_text().splitlines()
    added = [l[1:] for l in diff_lines if l.startswith("+") and not l.startswith("+++")]
    check("archived diff carries exactly 3 added CLAUDE.md lines", len(added) == 3)
    model_relay = next(l for l in added if l.startswith("- `model-relay/"))
    osc = next(l for l in added if l.startswith("- `optical-switching-constraint-chain/"))
    sal = next(l for l in added if l.startswith("- `scope-audit-lab/"))

    main_lines = git("show", main_sha + ":CLAUDE.md").splitlines()
    cur_lines = (REPO / "CLAUDE.md").read_text().splitlines()

    # union shape: current = main + insertions only (no deletions, no edits)
    opcodes = difflib.SequenceMatcher(a=main_lines, b=cur_lines, autojunk=False).get_opcodes()
    tags = {t for t, *_ in opcodes}
    check("CLAUDE.md vs main: only equal/insert opcodes (no deletion, no edit)", tags <= {"equal", "insert"})
    inserted = [cur_lines[j1:j2] for t, i1, i2, j1, j2 in opcodes if t == "insert"]
    flat = [l for chunk in inserted for l in chunk]
    check("inserted lines == the original +3 lines, verbatim", flat == [model_relay, osc, sal])

    # placement 1: model-relay after main's last top-index entry (the tools/ entry)
    tools_idx_m = max(i for i, l in enumerate(main_lines) if l.startswith("- `tools/` — gate-drift and term-collision checks"))
    check(
        "model-relay sits immediately after main's last top-index entry (tools/)",
        cur_lines[tools_idx_m + 1] == model_relay,
    )
    check(
        "main's section break (blank line + ## Reconciliation) still follows, unchanged",
        cur_lines[tools_idx_m + 2] == main_lines[tools_idx_m + 1]
        and cur_lines[tools_idx_m + 3] == main_lines[tools_idx_m + 2]
        and main_lines[tools_idx_m + 2] == "## Reconciliation and conventions",
    )

    # placement 2: OSC + SAL immediately after habitat-lag-dependency (their original anchor)
    hab_idx_m = max(i for i, l in enumerate(main_lines) if l.startswith("- `habitat-lag-dependency/`"))
    hab_idx_c = cur_lines.index(main_lines[hab_idx_m])
    check("optical-switching entry immediately after habitat-lag-dependency", cur_lines[hab_idx_c + 1] == osc)
    check("scope-audit-lab entry immediately after optical-switching", cur_lines[hab_idx_c + 2] == sal)
    check("main's reg-uncertainty-registry entry follows unchanged", cur_lines[hab_idx_c + 3] == main_lines[hab_idx_m + 1])

    # no deletions anywhere in the tree vs main
    check("no files deleted vs main", git("diff", "--diff-filter=D", "--name-only", main_sha, "HEAD").strip() == "")

    # every original +3 line is present exactly once
    for label, line in (("model-relay", model_relay), ("optical-switching", osc), ("scope-audit-lab", sal)):
        check(f"{label} entry present exactly once", cur_lines.count(line) == 1)

    print(f"\nlines: {12}   failing: {len(FAIL)}")
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())

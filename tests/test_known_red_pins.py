# SPDX-License-Identifier: CC0-1.0
"""KNOWN_RED.md's stated figures against an actual run.

tools/known_red_check.py reads the PIN block in KNOWN_RED.md section 19.
It reruns tools/known_answer.py and tools/run_manifest.py and fails on any
pin that disagrees. This test puts that comparison in the suite, so a
figure that drifts turns the suite red. It does not sit in prose until
somebody notices (section 16 sat at "33 in 6" for two merges after it
became 28 in 5).

The suite.failing pins are NOT checked here. Checking them means running
the suite, and this file is part of the suite. They read NOT_CHECKED here,
which is a state, not a pass. `python3 tools/known_red_check.py --suite`
checks them from outside.
"""

import os
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
TOOL = os.path.join(ROOT, "tools", "known_red_check.py")


class KnownRedPins(unittest.TestCase):

    def test_checker_selftest_passes(self):
        p = subprocess.run([sys.executable, TOOL, "--selftest"], cwd=ROOT,
                           capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)

    def test_stated_counts_match_the_run(self):
        # Note 2026-12-03 (WO-S3): this read `returncode == 0` and
        # assertIn("VERDICT: PASS"). Without --suite the suite.failing pins
        # are NOT_CHECKED, so the run is PASS_WITH_UNCHECKED, exit 3
        # (EXIT_CONTRACT.md section 1). What this test guards is unchanged:
        # no MISMATCH among the pins it can check.
        # Note 2026-12-03 (WO-S3b): exit 3 is "not a verdict", so with it
        # the tool prints no VERDICT line — a STATE line instead, quoting
        # the contract row. VERDICT lines appear only with exits 0 and 1.
        p = subprocess.run([sys.executable, TOOL], cwd=ROOT,
                           capture_output=True, text=True)
        out = p.stdout + p.stderr
        vlines = [l for l in out.splitlines() if l.startswith("VERDICT:")]
        slines = [l for l in out.splitlines() if l.startswith("STATE 3 ")]
        self.assertIn(" mismatch=0 ", out + " ", out)
        if " not_checked=0" in out:
            self.assertEqual(p.returncode, 0, out)
            self.assertEqual(len(vlines), 1, out)
            self.assertEqual(vlines[0].split()[1], "PASS", out)
            self.assertEqual(slines, [], out)
        else:
            self.assertEqual(p.returncode, 3, out)
            self.assertEqual(vlines, [], out)
            self.assertEqual(len(slines), 1, out)
            self.assertTrue(slines[0].startswith(
                "STATE 3 (not a verdict): PASS_WITH_UNCHECKED, "), out)
            self.assertIn("row(s) NOT_CHECKED", slines[0], out)
            self.assertIn("contract line followed", out, out)

    def test_the_block_is_not_empty(self):
        # An empty PIN block compares nothing and would pass. Require the
        # two scalar figures section 16 got wrong to be pinned.
        with open(os.path.join(ROOT, "KNOWN_RED.md"), encoding="utf-8") as f:
            text = f.read()
        sys.path.insert(0, os.path.join(ROOT, "tools"))
        try:
            import known_red_check as k
        finally:
            sys.path.pop(0)
        kinds = {p["kind"] for p in k.parse(text)}
        self.assertTrue({"ka.skipped.cases", "ka.skipped.metrics",
                         "rm.violation", "suite.failing"} <= kinds, kinds)


if __name__ == "__main__":
    unittest.main()

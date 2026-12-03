"""tools/merge_silent_loss.py in the repo suite: the constructed history is
built in a temp directory (a clean merge, a conflict resolved to one side, a
file both sides added, a `-s ours` merge, a moved line, a copied line, a
shallow clone), every state is reached, and the refusals fire. Nothing here
reads this repository's own history -- that is the sample file, and a test
pinned to live history would fail the day the history is rewritten for a
reason unrelated to the instrument."""
import importlib.util
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.path.join(ROOT, "tools", "merge_silent_loss.py")


def _load():
    spec = importlib.util.spec_from_file_location("merge_silent_loss", PATH)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@unittest.skipUnless(shutil.which("git"), "git not on PATH")
class TestMergeSilentLoss(unittest.TestCase):

    def test_selftest_green(self):
        mod = _load()
        self.assertEqual(mod.selftest(verbose=False), 0)

    def test_render_marks_refusal_not_zero(self):
        mod = _load()
        text = mod.render([{"merge": "deadbeef0", "status": "BASE_UNREACHABLE",
                            "base": None, "files": {}}])
        self.assertIn("BASE_UNREACHABLE", text)
        self.assertIn("refused 1", text)
        self.assertNotIn("0 files with loss", text)


    def test_selftest_green_with_no_git_identity(self):
        """WO-S2: HOME emptied and every identity variable removed, the
        selftest still passes, because the temp repo carries its own identity."""
        with tempfile.TemporaryDirectory() as home:
            env = {k: v for k, v in os.environ.items()
                   if k not in ("GIT_AUTHOR_NAME", "GIT_AUTHOR_EMAIL",
                                "GIT_COMMITTER_NAME", "GIT_COMMITTER_EMAIL", "EMAIL")}
            env.update(HOME=home, XDG_CONFIG_HOME=home, GIT_CONFIG_NOSYSTEM="1")
            # control: in this environment a commit with no identity really fails
            repo = os.path.join(home, "control")
            os.makedirs(repo)
            subprocess.run(["git", "init", "-q"], cwd=repo, env=env, check=True)
            ctl = subprocess.run(["git", "commit", "-q", "--allow-empty", "-m", "x"],
                                 cwd=repo, env=env, capture_output=True, text=True)
            if ctl.returncode == 0:
                self.skipTest("a git identity is still configured here; "
                              "cannot remove it for the control")
            r = subprocess.run([sys.executable, PATH, "--selftest"], env=env,
                               capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("checks, 0 failed", r.stdout)

    def test_planted_failed_commit_raises(self):
        """A commit the fixture depends on that fails (a pre-commit hook that
        exits 1) raises FixtureGitError naming the step, not a later KeyError."""
        mod = _load()
        with tempfile.TemporaryDirectory() as d:
            mod._init(d)
            hook = os.path.join(d, ".git", "hooks", "pre-commit")
            with open(hook, "w") as fh:
                fh.write("#!/bin/sh\necho planted pre-commit failure >&2\nexit 1\n")
            os.chmod(hook, 0o755)
            with self.assertRaises(mod.FixtureGitError) as cm:
                mod._commit(d, "planted")
        msg = str(cm.exception)
        self.assertIn("commit", msg)
        self.assertIn("exit 1", msg)
        self.assertIn("planted pre-commit failure", msg)

    def test_merge_that_is_not_a_conflict_raises(self):
        """The conflict step requires exit 1 with a CONFLICT line; any other
        failure (exit 128, as with no identity) raises instead of passing."""
        mod = _load()
        with tempfile.TemporaryDirectory() as d:
            mod._init(d)
            mod._commit(d, "base")
            with self.assertRaises(mod.FixtureGitError) as cm:
                mod._conflict(d, "no-such-branch")
        self.assertIn("expected a merge conflict", str(cm.exception))


if __name__ == "__main__":
    unittest.main()

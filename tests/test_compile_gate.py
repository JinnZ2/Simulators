"""
Repo-level test: every .py file in the tree compiles.

License: CC0
Dependencies: stdlib only (unittest)

The instrument that was missing. Three module-level syntax breaks sat on
main for days -- unclosed braces, a stray unindented tail spliced between
two copies of a function, a `from __future__` import pushed below a third
stacked docstring -- and were found only because tools/known_answer.py
happened to load those three files by path. A registry reaches what is
registered; it is not a scan. This is the scan.

Every failure is listed by path with the line and the message. A second
check reads the AST of every module that compiles: a top-level `def` or
`class` name bound twice in one module is a FAIL, listed by path and name
-- that is what a spliced file looks like when the splice happens to
parse (instrument-index/build_index.py: five names twice, the later
definition winning, invisible to compile()). The interpreter version is
printed on every run and in every report. One declared exemption, a file the tree records as needing Python 3.12
(PEP 701 f-strings); it is compiled when the interpreter is 3.12 or later
and reported as SKIPPED with its reason otherwise, never silently passed.

The gate was committed alone, before any repair, so its first run on the
record is red -- proving it can fail is part of what it is for.

    python3 -m unittest discover tests
"""

import ast
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKIP_DIRS = {".git", "__pycache__"}

# Declared, not inferred: the file names its own requirement (CLAUDE.md,
# relational/ entry: "requires Python 3.12+ (PEP 701 ...)").
REQUIRES_3_12 = {
    "relational/cartesian_vs_relational_demo.py",
}

# Declared by content, not by path: a reading-packet excerpt is a text
# rendering of source with a "# Excerpt of" header and "N| " line numbers.
# It carries a .py name and is not Python. Exempt only when EVERY non-blank
# line after the header is numbered (or a bare "..." gap marker);
# reported as SKIP with the reason.
# Added 2026-11-30: blind-reader-void12's Grok packets (0f009224, 3b963e78)
# made the gate red on 12 such files.
# Dated note 2026-12-03 (WO-S1, B-revised): the commits above are where the
# packets were checked; per tests/excerpt_registry.json the 12 files were
# added in 4722e04e (v1) and 0f009224 (v2). Content alone no longer exempts.
# A file is SKIPPED only if (1) its path is in tests/excerpt_registry.json,
# (2) its sha256 equals the registered one, (3) the excerpt form holds, with
# a source name after the header, and (4) it does not compile, so the SKIP
# reason "not Python" is true. Registered path with a different sha256:
# EXCERPT_CHANGED, its own failure. Excerpt-shaped but not registered, or
# registered but failing (3) or (4): compiled like any other file.
EXCERPT_HEADER = "# Excerpt of "
_NUMBERED = __import__("re").compile(r"^\s*(\d+\|( |$)|\.\.\.$)")
_HEADER_NAMED = __import__("re").compile(r"^# Excerpt of [^\s,]+\.py\b")
REGISTRY = os.path.join(ROOT, "tests", "excerpt_registry.json")


def load_registry(path=REGISTRY):
    """{path: sha256} from the excerpt registry; {} if the file is absent."""
    import json
    if not os.path.exists(path):
        return {}
    with open(path, "r", encoding="utf-8") as fh:
        return {e["path"]: e["sha256"] for e in json.load(fh)["excerpts"]}


def sha256_of(rel, root=ROOT):
    import hashlib
    with open(os.path.join(root, rel), "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def is_excerpt(rel, root=ROOT):
    """The excerpt form: a named "# Excerpt of <name>.py" header, then every
    non-blank line numbered "N| " or a bare "..." gap marker."""
    with open(os.path.join(root, rel), "r", encoding="utf-8", errors="replace") as fh:
        lines = fh.read().splitlines()
    if not lines or not _HEADER_NAMED.match(lines[0]):
        return False
    body = [l for l in lines[1:] if l.strip()]
    return bool(body) and all(_NUMBERED.match(l) for l in body)


def classify(rel, root=ROOT, registry=None):
    """SKIP, EXCERPT_CHANGED or COMPILE for one file (rules above)."""
    if registry is None:
        registry = load_registry(os.path.join(root, "tests", "excerpt_registry.json"))
    if rel not in registry:
        return "COMPILE"
    if sha256_of(rel, root) != registry[rel]:
        return "EXCERPT_CHANGED"
    if is_excerpt(rel, root) and compile_one(rel, root) is not None:
        return "SKIP"
    return "COMPILE"


def python_files(root=ROOT):
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        for f in sorted(filenames):
            if f.endswith(".py"):
                yield os.path.relpath(os.path.join(dirpath, f), root)


def compile_one(rel, root=ROOT):
    """Return None if the file compiles, else (lineno, msg).

    compile() rather than ast.parse(): ast.parse does not enforce the
    `from __future__` placement rule, and that is one of the failures.
    """
    path = os.path.join(root, rel)
    with open(path, "rb") as fh:
        src = fh.read()
    try:
        compile(src, path, "exec")
    except SyntaxError as e:
        return (e.lineno, e.msg)
    return None


def duplicate_toplevel(rel, root=ROOT):
    """Names bound more than once by a top-level def/class in one module.

    Direct children of the module body only: a def inside `if`/`try` is a
    conditional definition and is not read. Returns [(name, [lines])].
    """
    path = os.path.join(root, rel)
    with open(path, "rb") as fh:
        tree = ast.parse(fh.read(), path)
    seen = {}
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            seen.setdefault(node.name, []).append(node.lineno)
    return sorted((k, v) for k, v in seen.items() if len(v) > 1)


def interpreter():
    return "python %d.%d.%d" % sys.version_info[:3]


def sweep_full(root=ROOT, registry=None):
    """(n, red, skipped, dupes, changed); changed is [(rel, registered, found)]."""
    if registry is None:
        registry = load_registry(os.path.join(root, "tests", "excerpt_registry.json"))
    red, skipped, dupes, changed, n = [], [], [], [], 0
    on_312 = sys.version_info >= (3, 12)
    for rel in python_files(root):
        if rel in REQUIRES_3_12 and not on_312:
            skipped.append((rel, "requires Python 3.12 (PEP 701); interpreter is %s"
                            % interpreter()))
            continue
        kind = classify(rel, root, registry)
        if kind == "SKIP":
            skipped.append((rel, "registered reading-packet excerpt (numbered text, "
                                 "sha256 matches), not Python"))
            continue
        if kind == "EXCERPT_CHANGED":
            changed.append((rel, registry[rel], sha256_of(rel, root)))
            continue
        n += 1
        r = compile_one(rel, root)
        if r is not None:
            red.append((rel,) + r)
            continue
        for name, lines in duplicate_toplevel(rel, root):
            dupes.append((rel, name, lines))
    return n, red, skipped, dupes, changed


def sweep(root=ROOT, registry=None):
    """(n, red, skipped, dupes): the four values tools/known_red_check.py reads."""
    return sweep_full(root, registry)[:4]


def report(n, red, skipped, dupes, changed=()):
    lines = ["compile gate under %s" % interpreter(),
             "compiled %d files, %d red, %d skipped, %d duplicate top-level names"
             % (n, len(red), len(skipped), len(dupes))
             + (", %d EXCERPT_CHANGED" % len(changed) if changed else "")]
    for rel, lineno, msg in red:
        lines.append("  RED  %s:%s  %s" % (rel, lineno, msg))
    for rel, want, got in changed:
        lines.append("  EXCERPT_CHANGED %s  registered sha256 %s, found %s"
                     % (rel, want, got))
    for rel, name, at in dupes:
        lines.append("  DUP  %s  %s defined at lines %s" % (rel, name, ", ".join(map(str, at))))
    for rel, why in skipped:
        lines.append("  SKIP %s  (%s)" % (rel, why))
    return "\n".join(lines)


class EveryModuleCompiles(unittest.TestCase):

    def test_every_py_file_compiles(self):
        n, red, skipped, dupes, changed = sweep_full()
        text = report(n, red, skipped, dupes, changed)
        sys.stderr.write(text + "\n")
        self.assertEqual(red, [], text)

    def test_no_registered_excerpt_changed(self):
        """A registered excerpt whose bytes no longer match its sha256 fails
        here, with its own reason, and is not compiled or skipped."""
        n, red, skipped, dupes, changed = sweep_full()
        self.assertEqual(changed, [], report(n, red, skipped, dupes, changed))

    def test_exactly_the_registered_excerpts_are_skipped(self):
        """The real tree: the 12 registered Grok packet excerpts SKIP, and
        nothing else does (the PEP 701 skip only applies below 3.12)."""
        reg = load_registry()
        self.assertEqual(len(reg), 12)
        self.assertTrue(all("/grok_2026-11-19/" in p or "/grok_2026-11-19_v2/" in p
                            for p in reg))
        n, red, skipped, dupes, changed = sweep_full()
        excerpt_skips = sorted(r for r, _why in skipped if r not in REQUIRES_3_12)
        self.assertEqual(excerpt_skips, sorted(reg))
        for rel in reg:
            self.assertEqual(classify(rel), "SKIP", rel)

    def test_no_module_binds_a_toplevel_name_twice(self):
        n, red, skipped, dupes = sweep()
        text = report(n, red, skipped, dupes)
        self.assertEqual(dupes, [], text)

    def test_excerpt_exemption_is_content_bound(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            ok = os.path.join(d, "a.py")
            with open(ok, "w") as f:
                f.write("# Excerpt of x.py\n\n    1| def f(:\n    2|     pass\n")
            bad = os.path.join(d, "b.py")
            with open(bad, "w") as f:      # header present, one line unnumbered
                f.write("# Excerpt of x.py\n    1| x = 1\ndef f(:\n")
            plain = os.path.join(d, "c.py")
            with open(plain, "w") as f:
                f.write("def f(:\n")
            self.assertTrue(is_excerpt("a.py", d))
            self.assertFalse(is_excerpt("b.py", d))
            self.assertFalse(is_excerpt("c.py", d))
            # 2026-12-03 (WO-S1): content alone no longer exempts. Unregistered,
            # a.py is compiled (red); registered with its sha256, it skips.
            n, red, skipped, dupes = sweep(d, registry={})
            self.assertEqual(sorted(r[0] for r in red), ["a.py", "b.py", "c.py"])
            self.assertEqual(skipped, [])
            reg = {r: sha256_of(r, d) for r in ("a.py", "b.py", "c.py")}
            n, red, skipped, dupes = sweep(d, registry=reg)
            self.assertEqual(sorted(r[0] for r in red), ["b.py", "c.py"])
            self.assertEqual([s[0] for s in skipped], ["a.py"])

    def test_report_names_the_interpreter(self):
        text = report(0, [], [], [])
        self.assertIn(interpreter(), text)
        self.assertRegex(text, r"python \d+\.\d+\.\d+")

    def test_gate_can_fail(self):
        """A planted syntax error is reported by path, line and message."""
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, "sub"))
            with open(os.path.join(d, "sub", "bad.py"), "w") as fh:
                fh.write("def f(:\n    pass\n")
            with open(os.path.join(d, "good.py"), "w") as fh:
                fh.write("x = 1\n")
            n, red, skipped, dupes = sweep(d)
        self.assertEqual(n, 2)
        self.assertEqual(skipped, [])
        self.assertEqual(dupes, [])
        self.assertEqual(len(red), 1)
        self.assertEqual(red[0][0], os.path.join("sub", "bad.py"))
        self.assertEqual(red[0][1], 1)

    def test_duplicate_check_can_fail_and_can_pass(self):
        """A planted duplicate def is reported by path and name with both
        lines; a clean control with the same names once, and a conditional
        redefinition inside try/except, are not."""
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "dup.py"), "w") as fh:
                fh.write("def f():\n    return 1\n\nclass K:\n    pass\n\n"
                         "def f():\n    return 2\n")
            with open(os.path.join(d, "clean.py"), "w") as fh:
                fh.write("def f():\n    return 1\n\nclass K:\n    pass\n\n"
                         "try:\n    from os import path as f\nexcept ImportError:\n"
                         "    def f():\n        return 3\n")
            n, red, skipped, dupes = sweep(d)
        self.assertEqual(red, [])
        self.assertEqual(dupes, [("dup.py", "f", [1, 7])])
        text = report(n, red, skipped, dupes)
        self.assertIn("DUP  dup.py  f defined at lines 1, 7", text)

    def test_skip_names_the_version_it_applies_under(self):
        """The PEP 701 skip fires only below 3.12 and says which interpreter
        it fired under; on 3.12+ the file is compiled instead."""
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            rel = next(iter(REQUIRES_3_12))
            os.makedirs(os.path.join(d, os.path.dirname(rel)))
            with open(os.path.join(d, rel), "w") as fh:
                fh.write("x = 1\n")
            n, red, skipped, dupes = sweep(d)
        if sys.version_info >= (3, 12):
            self.assertEqual(skipped, [])
            self.assertEqual(n, 1)
        else:
            self.assertEqual(n, 0)
            self.assertEqual(len(skipped), 1)
            self.assertIn("3.12", skipped[0][1])
            self.assertIn(interpreter(), skipped[0][1])


class ExcerptRegistryProbes(unittest.TestCase):
    """WO-S1 (B-revised) probes, each in its own temporary tree.

    The order names P01-P03, P04, P08, P10; P05-P07 and P09 are not named in
    it and are not invented here. P01-P03 are REVIEW-342's three RED probes,
    each REGISTERED with its own matching sha256, so a registry entry alone
    cannot exempt anything.
    """

    PROBES = {
        # name: (content, registered?, expected)
        "P01": ("# Excerpt of x.py\n    1| x = 1\ndef f(:\n", True, "RED"),      # one unnumbered line
        "P02": ("# Excerpt of x.py\ndef f(:\n    pass\n", True, "RED"),          # header + real broken code
        "P03": ("def f(:\n    pass\n", True, "RED"),                              # plain broken file
        "P04": ("# Excerpt of x.py\n\n    1| def f(:\n    2|     pass\n", False, "RED"),  # unregistered excerpt
        "P08": ("# Excerpt of \n    1| def f(:\n    2|     pass\n", True, "RED"),  # no source name
        "P10": ("# Excerpt of x.py\n1| 2\n", True, "COMPILED_OK"),               # valid Python: 1 | 2
        "P10u": ("# Excerpt of x.py\n1| 2\n", False, "COMPILED_OK"),             # same, unregistered
    }

    def _run(self, content, registered, tamper=False):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "probe.py"), "w") as fh:
                fh.write(content)
            reg = {"probe.py": sha256_of("probe.py", d)} if registered else {}
            if tamper:
                with open(os.path.join(d, "probe.py"), "a") as fh:
                    fh.write("    9| y = 2\n")
            kind = classify("probe.py", d, reg)
            result = sweep_full(d, reg)
        return kind, result

    def test_probes(self):
        for name, (content, registered, expected) in sorted(self.PROBES.items()):
            with self.subTest(probe=name):
                kind, (n, red, skipped, dupes, changed) = self._run(content, registered)
                self.assertEqual(skipped, [], "%s must not be skipped" % name)
                self.assertEqual(changed, [])
                self.assertEqual(kind, "COMPILE")
                self.assertEqual(n, 1)
                if expected == "RED":
                    self.assertEqual([r[0] for r in red], ["probe.py"])
                else:
                    self.assertEqual(red, [])

    def test_registered_matching_excerpt_skips(self):
        """Control: the same form as P04, registered with its sha256, SKIPs."""
        kind, (n, red, skipped, dupes, changed) = self._run(
            self.PROBES["P04"][0], registered=True)
        self.assertEqual(kind, "SKIP")
        self.assertEqual((n, red, changed), (0, [], []))
        self.assertEqual([s[0] for s in skipped], ["probe.py"])

    def test_registered_path_with_changed_bytes_is_excerpt_changed(self):
        """Registered path, sha256 differs (still excerpt-shaped): EXCERPT_CHANGED,
        reported with both hashes, neither skipped nor compiled."""
        kind, (n, red, skipped, dupes, changed) = self._run(
            self.PROBES["P04"][0], registered=True, tamper=True)
        self.assertEqual(kind, "EXCERPT_CHANGED")
        self.assertEqual((n, red, skipped), (0, [], []))
        self.assertEqual([c[0] for c in changed], ["probe.py"])
        self.assertNotEqual(changed[0][1], changed[0][2])
        text = report(n, red, skipped, dupes, changed)
        self.assertIn("EXCERPT_CHANGED probe.py  registered sha256 ", text)

    def test_registry_file_matches_the_tree(self):
        """Every registered path exists and its sha256 matches now."""
        reg = load_registry()
        for rel, want in reg.items():
            with self.subTest(path=rel):
                self.assertTrue(os.path.exists(os.path.join(ROOT, rel)))
                self.assertEqual(sha256_of(rel), want)


if __name__ == "__main__":
    unittest.main()

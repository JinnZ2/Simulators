"""Each WO-S1 probe under the #342 gate (e5b4fca, content-only exemption) and
under the WO-S1 gate (registry + sha256 + form + does-not-compile)."""
# Note 2026-12-03: /tmp/s1/base was a git worktree of e5b4fca, removed after this run.
import importlib.util, os, sys, tempfile
def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m
old = load("/tmp/s1/base/tests/test_compile_gate.py", "old_gate")
new = load("/tmp/sim/tests/test_compile_gate.py", "new_gate")
P = new.ExcerptRegistryProbes.PROBES
print("probe  registered  old(#342 e5b4fca)  new(WO-S1)  expected")
bad = 0
for name, (content, registered, expected) in sorted(P.items()):
    with tempfile.TemporaryDirectory() as d:
        open(os.path.join(d, "probe.py"), "w").write(content)
        reg = {"probe.py": new.sha256_of("probe.py", d)} if registered else {}
        n, red, sk, du = old.sweep(d)
        o = "SKIP" if sk else ("RED" if red else "COMPILED_OK")
        n, red, sk, du, ch = new.sweep_full(d, reg)
        w = "SKIP" if sk else ("EXCERPT_CHANGED" if ch else ("RED" if red else "COMPILED_OK"))
    bad += (w != expected)
    print("%-6s %-11s %-18s %-11s %s" % (name, registered, o, w, expected))
print("mismatches vs expected (new gate): %d" % bad)
sys.exit(1 if bad else 0)

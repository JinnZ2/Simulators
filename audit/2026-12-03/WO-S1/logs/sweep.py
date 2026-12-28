import sys; sys.path.insert(0, 'tests')
import test_compile_gate as g
n, red, skipped, dupes, changed = g.sweep_full()
print(g.report(n, red, skipped, dupes, changed))
ex = [r for r, _ in skipped if r not in g.REQUIRES_3_12]
print("excerpt skips: %d, red: %d, EXCERPT_CHANGED: %d" % (len(ex), len(red), len(changed)))
sys.exit(0 if (len(ex) == 12 and not red and not changed) else 1)

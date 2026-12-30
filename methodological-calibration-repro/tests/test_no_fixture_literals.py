"""Guard: instrument code must not branch on fixture or case identifiers.

Fails if any instrument source contains a fixture-id-shaped literal. Channel-id
constants (MG001-C0x, MG002-Cxx, MG003-C0x) and INSTRUMENT strings are allowed.
Run: python3 tests/test_no_fixture_literals.py   (stdlib only)
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "..", "mgrepro")
FORBIDDEN = re.compile(r"MG00\d-(?:F\d|E\d|META)|EMP-MG|MG-X|-F0\d|-F1\d|META0\d")


def main():
    bad = []
    for name in sorted(os.listdir(SRC)):
        if not name.endswith(".py"):
            continue
        with open(os.path.join(SRC, name), encoding="utf-8") as fh:
            for n, line in enumerate(fh, 1):
                if FORBIDDEN.search(line):
                    bad.append(f"{name}:{n}: {line.strip()}")
    if bad:
        print("FAIL: fixture-id literals in instrument code")
        print("\n".join(bad))
        return 1
    print("PASS: no fixture-id literals in mgrepro/*.py")
    return 0


if __name__ == "__main__":
    sys.exit(main())

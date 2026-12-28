#!/usr/bin/env python3
"""SIM-AUD-004 step 1: static (AST) enumeration of test items. Executes nothing.

Population rule (PROPOSED, stated so it can be argued with):
  A TEST ITEM is
    (a) a method named test* on a class whose bases include a name ending in
        "TestCase"  (unittest convention; any tracked .py file), or
    (b) a module-level function named test*, in a file whose basename matches
        test_*.py or *_test.py  (pytest convention), or
    (c) a method named test* on a class named Test* that has no __init__, in a
        file matching (b)'s name pattern  (pytest convention).
  Items defined inside function bodies, inherited methods, parametrisations and
  subTests are NOT separately enumerated; a runner that reports them produces
  ids with no static row, and those are listed as DISCOVERED_NOT_STATIC.

  ARCHIVED = path has a component named `archive` or `legacy`; else ACTIVE.

Input: `git ls-files '*.py'` of the checkout. Output: JSON lines on stdout.
Stdlib only. CC0.
"""
import ast
import json
import os
import re
import subprocess
import sys

ROOT = sys.argv[1] if len(sys.argv) > 1 else "."
NAME_PAT = re.compile(r"^(test_.*|.*_test)\.py$")


def archived(path):
    parts = path.split("/")[:-1]
    return any(p in ("archive", "legacy") for p in parts)


def base_names(cls):
    out = []
    for b in cls.bases:
        if isinstance(b, ast.Name):
            out.append(b.id)
        elif isinstance(b, ast.Attribute):
            out.append(b.attr)
    return out


def deco_names(fn):
    out = []
    for d in fn.decorator_list:
        node = d.func if isinstance(d, ast.Call) else d
        parts = []
        while isinstance(node, ast.Attribute):
            parts.append(node.attr)
            node = node.value
        if isinstance(node, ast.Name):
            parts.append(node.id)
        out.append(".".join(reversed(parts)))
    return out


def imports(tree):
    mods = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            for a in n.names:
                mods.add(a.name.split(".")[0])
        elif isinstance(n, ast.ImportFrom) and n.level == 0 and n.module:
            mods.add(n.module.split(".")[0])
    return sorted(mods)


def main():
    files = subprocess.run(["git", "-C", ROOT, "ls-files", "*.py"],
                           capture_output=True, text=True, check=True).stdout.split()
    local_names = set()
    for f in subprocess.run(["git", "-C", ROOT, "ls-files"], capture_output=True,
                            text=True, check=True).stdout.split():
        for part in f.split("/"):
            local_names.add(part[:-3] if part.endswith(".py") else part)
    std = set(sys.stdlib_module_names)
    for path in files:
        name_match = bool(NAME_PAT.match(os.path.basename(path)))
        try:
            src = open(os.path.join(ROOT, path), "rb").read()
            tree = ast.parse(src, filename=path)
        except (SyntaxError, ValueError) as e:
            if name_match:
                print(json.dumps({"kind": "UNPARSEABLE", "path": path,
                                  "archived": archived(path), "error": repr(e)}))
            continue
        imps = imports(tree)
        deps = [m for m in imps if m not in std and m not in local_names and m != "__future__"]
        local = [m for m in imps if m not in std and m in local_names]
        items = []
        for node in tree.body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith("test") and name_match:
                items.append(("", node, "pytest_function"))
            if isinstance(node, ast.ClassDef):
                bases = base_names(node)
                is_tc = any(b.endswith("TestCase") for b in bases)
                has_init = any(isinstance(m, ast.FunctionDef) and m.name == "__init__" for m in node.body)
                is_pt = name_match and node.name.startswith("Test") and not has_init
                if not (is_tc or is_pt):
                    continue
                for m in node.body:
                    if isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef)) and m.name.startswith("test"):
                        items.append((node.name, m, "unittest_method" if is_tc else "pytest_method"))
        for cls, fn, style in items:
            print(json.dumps({
                "kind": "ITEM", "path": path, "cls": cls, "name": fn.name,
                "line": fn.lineno, "style": style, "name_match": name_match,
                "archived": archived(path), "decorators": deco_names(fn),
                "third_party": deps, "local_imports": local,
                "nargs": len(fn.args.args) - (1 if cls else 0),
            }))


if __name__ == "__main__":
    main()

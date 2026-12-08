#!/usr/bin/env python3
"""agent_preflight.py - stdlib + git. Checks AGENT_ROUTINE.md gates G1, G3 (local refs), G4, G5;
reports G10 (identity) without holding.

  python3 tools/agent_preflight.py REPO [--base main] [--remote origin]
                                   [--id-regex 'GAP-\\d+|NP-\\d+'] [--id-assign-regex '^\\| (GAP-\\d+) \\|']
                                   [--no-fetch] [--branch NAME]
  python3 tools/agent_preflight.py --selftest

Prints PASS or HOLD with one line per reason. Exit 0 PASS, 1 HOLD, 2 usage/git error.
G10 is REPORT ONLY: it never adds a hold, so the exit code four CI callers read is unchanged
(audit/preflight-consumers/README.md).
Read-only: it fetches, it never commits, rebases or pushes.
"""
import argparse, json, os, re, shutil, subprocess, sys, tempfile
from collections import Counter

from datetime import datetime

TRAILERS = ["Agent", "Model", "Session", "Based-on", "Scope", "Not-checked"]
# Commits committed before the routine existed cannot carry its trailers; G5 reports them as
# PRE_ROUTINE instead of HOLD. Source: JinnZ2/JinnZ2#52 (AGENT_ROUTINE.md + this tool) merged at this time.
ROUTINE_SINCE = "2026-12-02T13:37:05+00:00"
# G10 (AGENT_ROUTINE v0.4): the merging agent names its underlying model in `Model:`.
# G5 only asks for a non-blank value, so `Model: unknown` or a placeholder passes G5 and names nothing.
# WO-NEXT, 2026-12-08. Reference: the DeepSeek return (dispatch/returns/WO-NEXT/WO-NEXT_DeepSeek_G10.txt,
# a different family, untested by its author). Kept from it: the four states and report-only. Not kept: its
# model-family substring list ("o1", "phi", "yi" match inside ordinary words), and a family list at all:
# G10 asks whether a model is named, not whether its family is known; family is G11's question.
G10_UNKNOWN = {"unknown", "not stated", "not known", "unstated", "unknown model"}
G10_PLACEHOLDER = {"-", "--", "?", "n/a", "na", "none", "null", "nil", "todo", "tbd", "tba", "missing",
                   "blocked", "not_applicable", "not applicable", "unspecified", "self-reported",
                   "self reported", "same as above", "see above", "default", "test", "model", "unset", "empty"}


def g10_state(body):
    """NAMED | UNKNOWN | PLACEHOLDER | MISSING for one commit message. Pure; no git."""
    m = re.search(r"^Model:[ \t]*(.*)$", body, re.M)
    value = m.group(1).strip() if m else ""
    low = re.sub(r"\s+", " ", value.lower()).strip(" .")
    if not low:
        return "MISSING"
    if low in G10_UNKNOWN or low.startswith("unknown"):
        return "UNKNOWN"
    if low in G10_PLACEHOLDER or len(low) < 2 or not re.search(r"[a-z]", low):
        return "PLACEHOLDER"
    return "NAMED"


# Operator = the app/route the agent ran in, as the owner observes it (a model name is a self-report;
# the operator is the observable). Required on commits from this time on; owner approval 2026-12-02.
OPERATOR_SINCE = "2026-12-02T21:00:00+00:00"


def git(repo, *a, ok=False):
    r = subprocess.run(["git", "-C", repo, *a], capture_output=True, text=True)
    if r.returncode and not ok:
        raise RuntimeError(f"git {' '.join(a)}: {r.stderr.strip()}")
    return r.stdout.strip()


# SIM-AUD-001-R1 (WO-P1a, 2026-12-02): every way gh can fail is a declared G3 PARTIAL with its
# reason, never an exception and never a bare PASS: fails to launch, exits nonzero, returns
# invalid JSON or an unexpected shape, or vanishes between which() and the run.
def gh_unavailable():
    """None if gh launches, else the reason it cannot be used."""
    if not shutil.which("gh"):
        return "no gh"
    try:
        r = subprocess.run(["gh", "--version"], capture_output=True, text=True)
    except OSError as e:
        return f"gh failed to launch: {type(e).__name__}: {e.strerror or e}"
    return f"gh --version exited {r.returncode}" if r.returncode else None


def gh_json(*args):
    """(data, None) from a gh call that prints JSON, or (None, reason). Never raises for gh failures."""
    try:
        r = subprocess.run(["gh", *args], capture_output=True, text=True)
    except OSError as e:
        return None, f"gh failed to launch: {type(e).__name__}: {e.strerror or e}"
    if r.returncode:
        last = (r.stderr.strip().splitlines() or [""])[-1][:120]
        return None, f"gh {args[0]} exited {r.returncode}: {last}"
    try:
        return json.loads(r.stdout), None
    except ValueError as e:
        return None, f"gh {args[0]} returned invalid JSON: {e}"


def check(repo, base="main", remote="origin", id_regex=None, fetch=True, branch=None, id_assign_regex=None,
          routine_since=ROUTINE_SINCE, operator_since=OPERATOR_SINCE):
    holds, notes = [], []
    gates = {"G1": "PASS", "G3": "PASS", "G4": "NOT_CONFIGURED", "G5": "PASS", "G10": "NOT_APPLICABLE"}
    if fetch:
        # all branch heads, not just base: shallow single-branch clones otherwise see no one else
        git(repo, "fetch", "-q", "--depth", "200", remote, f"+refs/heads/*:refs/remotes/{remote}/*", ok=True)
    head_ref = f"{remote}/{base}" if git(repo, "rev-parse", "-q", "--verify", f"{remote}/{base}", ok=True) else base
    mb = git(repo, "merge-base", "HEAD", head_ref, ok=True)
    tip = git(repo, "rev-parse", head_ref)
    branch = branch or git(repo, "rev-parse", "--abbrev-ref", "HEAD")
    if branch in (base, "HEAD"):
        holds.append(f"on {branch}: work belongs on a branch")
    # already in base: HEAD is an ancestor of base (merged, or no new commits). A PR event processed
    # after its own merge would otherwise count the merge commit as "behind" (false HOLD, 2026-12-02).
    if mb and mb == git(repo, "rev-parse", "HEAD") and mb != tip:
        notes.append(f"already contained in {head_ref} (merged, or no new commits): nothing to submit; G1 not applied")
        notes.append("gates: all NOT_APPLICABLE (already in base)")
        return holds, notes
    # G1
    if mb != tip:
        behind = git(repo, "rev-list", "--count", f"HEAD..{head_ref}")
        holds.append(f"G1 behind {head_ref} by {behind} commit(s): resync and re-read your scope")
    mine = set(filter(None, git(repo, "diff", "--name-only", f"{mb}..HEAD").splitlines())) if mb else set()
    if mb and mb != tip:
        theirs = set(filter(None, git(repo, "diff", "--name-only", f"{mb}..{head_ref}").splitlines()))
        both = sorted(mine & theirs)
        if both:
            holds.append("G1 paths changed on both sides: " + ", ".join(both[:10]))
    if branch not in (base, "HEAD") and not re.match(r"^[a-z0-9-]+/[a-z0-9._-]+/[a-z0-9._-]+$", branch):
        notes.append(f"naming: branch '{branch}' is not <agent>/<area>/<topic>; others can't see who holds it")
    # G3a open PRs on GitHub (needs gh + a token; skipped otherwise)
    slug = re.sub(r"\.git$", "", re.sub(r"^.*github\.com[:/]", "", git(repo, "remote", "get-url", remote, ok=True)))
    # SIM-AUD-001 (GPT, 2026-12-02): a missing gh raised FileNotFoundError; test for it first
    unread = gh_unavailable() if slug else "no GitHub remote"
    rows = []
    if unread is None:
        pulls, unread = gh_json("api", f"repos/{slug}/pulls?state=open&per_page=100")
        if unread is None:
            try:
                rows = [(str(x["number"]), str(x["head"]["ref"]), x.get("draft") is True) for x in pulls]
            except (TypeError, KeyError, AttributeError) as e:
                unread = f"gh api returned an unexpected shape: {type(e).__name__}"
    if unread is None:
        files_unread = []
        for num, ref, draft in rows:
            if ref == branch:
                continue
            files, why = gh_json("api", f"repos/{slug}/pulls/{num}/files?per_page=100")
            if why is None:
                try:
                    names = {str(x["filename"]) for x in files}
                except (TypeError, KeyError, AttributeError) as e:
                    why = f"unexpected shape: {type(e).__name__}"
            if why:
                files_unread.append(f"#{num} ({why})")
                continue
            ov = sorted(mine & names)
            if ov:
                notes.append(f"G3 open PR #{num} ({ref}{', draft' if draft else ''}) touches: {', '.join(ov[:6])}"
                             " -> name it; overlapping PRs merge in PR-number order, the later one resyncs")
        if files_unread:
            notes.append("G3 files not read for open PR(s): " + "; ".join(files_unread[:6]) + " -> check those by hand")
            gates["G3"] = f"PARTIAL(PR files unread: {len(files_unread)} of {len(rows)})"
    elif unread == "no gh":
        notes.append("G3 open PRs not read (no gh); fetched branches checked only"); gates["G3"] = "PARTIAL(no PR list: no gh)"
    else:
        notes.append(f"G3 open PRs not read ({unread}); fetched branches checked only; check the PR list by hand")
        gates["G3"] = f"PARTIAL(no PR list: {unread})"
    # G3 (local and fetched remote branches)
    for ref in git(repo, "for-each-ref", "--format=%(refname:short)", f"refs/remotes/{remote}", "refs/heads").splitlines():
        if ref in (branch, head_ref, f"{remote}/HEAD", base, remote) or ref.endswith("/" + branch):
            continue
        rb = git(repo, "merge-base", ref, head_ref, ok=True)
        if not rb:
            continue
        other = set(filter(None, git(repo, "diff", "--name-only", f"{rb}..{ref}", ok=True).splitlines()))
        ov = sorted(mine & other)
        if ov:
            notes.append(f"G3 branch {ref} also touches: {', '.join(ov[:6])} (name it in the PR or reconcile)")
    # G4. --id-regex alone cannot tell a reference to an existing id from a reassignment, so a
    # match against base is a NOTE. --id-assign-regex declares where ids are ASSIGNED in this repo
    # (group 1 = the id, else the whole match); a collision between assignments is a HOLD.
    # (2026-12-02: every reference to an existing id used to HOLD.)
    def ids(rx, text):
        return {m.group(1) if rx.groups else m.group(0) for m in rx.finditer(text)}
    if (id_regex or id_assign_regex) and mb:
        diff = git(repo, "diff", f"{mb}..HEAD").splitlines()
        plus = "\n".join(l[1:] for l in diff if l.startswith("+") and not l.startswith("+++"))
        minus = "\n".join(l[1:] for l in diff if l.startswith("-") and not l.startswith("---"))
        if id_assign_regex:
            rx = re.compile(id_assign_regex, re.M)
            gates["G4"] = "PASS"
            # SIM-AUD-002 (GPT, 2026-12-02): count assignments, not just distinct ids, so an id
            # assigned twice in one change is seen (sets dropped the multiplicity)
            grab = lambda t: Counter(m.group(1) if rx.groups else m.group(0) for m in rx.finditer(t))
            net = grab(plus) - grab(minus)
            dup = sorted(i for i, k in net.items() if k > 1)
            if dup:
                holds.append("G4 id(s) assigned more than once in this change: " + ", ".join(f"{i} x{net[i]}" for i in dup[:10]))
            new_ids = set(net)
            if new_ids:
                # candidate files by literal id (git grep -E has no \\d); the assign pattern is applied in Python
                args = ["grep", "-l", "-F"] + [x for i in sorted(new_ids) for x in ("-e", i)] + [head_ref]
                files = git(repo, *args, ok=True).splitlines()
                on_base = set()
                for f in files:
                    on_base |= ids(rx, git(repo, "show", f, ok=True))
                clash = sorted(new_ids & on_base)
                if clash:
                    holds.append(f"G4 id(s) already ASSIGNED on {head_ref}: " + ", ".join(clash[:10]))
        elif id_regex:
            gates["G4"] = "REFERENCE_ONLY(no assign pattern)"
            rx = re.compile(id_regex)
            new_ids = ids(rx, plus) - ids(rx, minus)
            if new_ids:
                pat = "|".join(re.escape(i) for i in sorted(new_ids))
                hits = git(repo, "grep", "-l", "-E", pat, head_ref, ok=True)
                if hits:
                    notes.append(f"G4 id(s) on added lines already exist on {head_ref}: " + ", ".join(sorted(new_ids)[:10])
                                 + " -> reference or collision? check by hand, or declare --id-assign-regex")
    # G5
    if mb:
        pre, g10 = [], []
        rs, os_ = datetime.fromisoformat(routine_since), datetime.fromisoformat(operator_since)
        for sha in git(repo, "rev-list", f"{mb}..HEAD").splitlines():
            body = git(repo, "log", "-1", "--format=%B", sha)
            when = datetime.fromisoformat(git(repo, "log", "-1", "--format=%cI", sha).strip())
            if when < rs:
                pre.append(sha[:7])
                continue
            g10.append((sha[:7], g10_state(body)))
            required = TRAILERS + (["Operator"] if when >= os_ else [])
            missing = [t for t in required if not re.search(rf"^{t}:\s*\S", body, re.M)]
            if missing:
                holds.append(f"G5 commit {sha[:7]} missing trailer(s): {', '.join(missing)}")
            if re.search(r"Co-authored-by:.*users\.noreply\.github\.com", body, re.I):
                holds.append(f"G5 commit {sha[:7]} names a GitHub account as co-author; check it is a system that committed")
        if pre:
            notes.append(f"G5 PRE_ROUTINE: {len(pre)} commit(s) committed before {routine_since} not checked for trailers: "
                         + ", ".join(pre[:10]))
            if not any(h.startswith("G5") for h in holds):
                gates["G5"] = f"PASS(PRE_ROUTINE {len(pre)})"
        # G10, report only: never appended to holds
        if g10:
            unnamed = [(c, st) for c, st in g10 if st != "NAMED"]
            if unnamed:
                gates["G10"] = f"REPORT({len(unnamed)} of {len(g10)} not named)"
                notes.append("G10 REPORT_ONLY: commit(s) naming no model: " + ", ".join(f"{c}={st}" for c, st in unnamed[:10])
                             + " -> may post, branch and open a PR; may not merge; the PR waits for G11 review"
                             " (a named, different-family reviewer). Exit code unchanged.")
            else:
                gates["G10"] = f"PASS({len(g10)} named)"
    for g in gates:
        if any(h.startswith(g) for h in holds):
            gates[g] = "HOLD"
    if any(h.startswith("G1") for h in holds):
        gates["G1"] = "HOLD"
    # SIM-AUD-003 (GPT, 2026-12-02): say per gate what ran, so an unconfigured gate can't hide in a PASS
    notes.append("gates: " + ", ".join(f"{g}={v}" for g, v in gates.items()))
    return holds, notes


def selftest():
    d = tempfile.mkdtemp()
    run = lambda *a: subprocess.run(["git", "-C", d, *a], capture_output=True, check=True)
    run("init", "-q", "-b", "main"); run("config", "user.email", "t@t"); run("config", "user.name", "t")
    open(os.path.join(d, "a.txt"), "w").write("ID-001\n"); run("add", "."); run("commit", "-qm", "base")
    run("checkout", "-qb", "work")
    open(os.path.join(d, "a.txt"), "a").write("ID-001 again\n")
    run("commit", "-qam", "x\n\nAgent: t\nModel: t\nSession: none\nBased-on: x\nScope: a.txt\nNot-checked: none")
    h, n = check(d, fetch=False, id_regex=r"ID-\d+")
    c1 = not any(x.startswith("G4") for x in h) and any(x.startswith("G4") for x in n)  # reference -> note
    h, _ = check(d, fetch=False, id_assign_regex=r"^(ID-\d+)$")
    c6 = not any(x.startswith("G4") for x in h)        # "ID-001 again" is a reference, not an assignment
    open(os.path.join(d, "a.txt"), "a").write("ID-001\n")
    run("commit", "-qam", "y\n\nAgent: t\nModel: t\nSession: none\nBased-on: x\nScope: a.txt\nNot-checked: none")
    h, _ = check(d, fetch=False, id_assign_regex=r"^(ID-\d+)$")
    c5 = any(x.startswith("G4") for x in h)            # "ID-001" assigned again at line start -> hold
    open(os.path.join(d, "b.txt"), "w").write("ok\n"); run("add", "."); run("commit", "-qm", "no trailers")
    h, _ = check(d, fetch=False)
    c2 = any(x.startswith("G5") for x in h)
    run("checkout", "-q", "main"); open(os.path.join(d, "a.txt"), "a").write("main moved\n"); run("commit", "-qam", "m")
    run("checkout", "-q", "work"); h, _ = check(d, fetch=False)
    c3 = any(x.startswith("G1") for x in h)
    # merged: base takes the branch with a merge commit -> no false G1 hold
    run("checkout", "-q", "main"); run("merge", "-q", "--no-ff", "-X", "theirs", "-m", "merge work", "work")
    run("checkout", "-q", "work"); h, n = check(d, fetch=False)
    c4 = not h and any("already contained" in x for x in n)
    # SIM-AUD-002: a new id assigned twice in one change -> hold
    run("checkout", "-q", "-b", "dup", "main")
    open(os.path.join(d, "c.txt"), "w").write("ID-777\nID-777\n")
    run("add", "."); run("commit", "-qm", "d\n\nAgent: t\nModel: t\nSession: none\nBased-on: x\nScope: c.txt\nNot-checked: none")
    h, n = check(d, fetch=False, id_assign_regex=r"^(ID-\d+)$")
    c7 = any("more than once" in x for x in h)
    # SIM-AUD-003: no id config -> the gate line says G4=NOT_CONFIGURED
    h, n = check(d, fetch=False)
    c8 = any("G4=NOT_CONFIGURED" in x for x in n)
    # SIM-AUD-001: gh missing with a GitHub remote -> note, no exception
    run("remote", "add", "origin", "https://github.com/JinnZ2/none.git")
    old_path = os.environ["PATH"]
    gitdir = tempfile.mkdtemp(); os.symlink(shutil.which("git"), os.path.join(gitdir, "git"))
    os.environ["PATH"] = gitdir
    try:
        h, n = check(d, fetch=False); c9 = any("no gh" in x for x in n)
    except FileNotFoundError:
        c9 = False
    finally:
        os.environ["PATH"] = old_path

    # Injected fake gh (WO-P1d, 2026-12-02): no check below runs the real gh or touches the network,
    # so the self-test gives the same result with or without gh installed. PATH = git + the fake only.
    # The fake logs each call so a check can confirm the fake (not a real gh) was the one used.
    def check_with_fake_gh(body, **kw):
        fake = tempfile.mkdtemp(); gh = os.path.join(fake, "gh"); log = os.path.join(fake, "calls")
        with open(gh, "w") as fh:
            fh.write(body.replace("#!/bin/sh\n", f"#!/bin/sh\necho \"$*\" >> '{log}'\n", 1))
        os.chmod(gh, 0o755)
        os.environ["PATH"] = gitdir + os.pathsep + fake
        try:
            h, n = check(d, fetch=False, **kw)
        finally:
            os.environ["PATH"] = old_path
        calls = open(log).read().split("\n") if os.path.exists(log) else []
        return h, n, [c for c in calls if c]
    # healthy gh, no open PRs: G3 has nothing to compare, so c10/c11 test G5 alone
    GH_NO_PRS = '#!/bin/sh\ncase "$1" in --version) echo gh; exit 0;; esac\necho "[]"\n'
    # G5 PRE_ROUTINE: a trailer-less commit dated before ROUTINE_SINCE is reported, not held
    run("checkout", "-q", "-b", "old", "main")
    open(os.path.join(d, "o.txt"), "w").write("old\n"); run("add", ".")
    env_old = dict(os.environ, GIT_COMMITTER_DATE="2026-11-01T00:00:00+00:00", GIT_AUTHOR_DATE="2026-11-01T00:00:00+00:00")
    subprocess.run(["git", "-C", d, "commit", "-qm", "pre-routine, no trailers"], env=env_old, check=True)
    h, n, calls = check_with_fake_gh(GH_NO_PRS, branch="x/y/z")
    c10 = (not any(x.startswith("G5") for x in h) and any("PRE_ROUTINE" in x for x in n)
           and any(c.startswith("api ") for c in calls))           # the fake answered, not a real gh
    # Operator required after OPERATOR_SINCE
    open(os.path.join(d, "p.txt"), "w").write("new\n"); run("add", ".")
    env_new = dict(os.environ, GIT_COMMITTER_DATE="2027-01-01T00:00:00+00:00", GIT_AUTHOR_DATE="2027-01-01T00:00:00+00:00")
    subprocess.run(["git", "-C", d, "commit", "-qm",
                    "new\n\nAgent: t\nModel: t\nSession: none\nBased-on: x\nScope: p.txt\nNot-checked: none"],
                   env=env_new, check=True)
    h, n, calls = check_with_fake_gh(GH_NO_PRS, branch="x/y/z")
    c11 = any(x.startswith("G5") and "Operator" in x for x in h) and any(c.startswith("api ") for c in calls)
    # SIM-AUD-001-R1 (WO-P1a): gh present but failing, each way -> declared G3 PARTIAL with the reason.
    # No network: a fake gh on PATH; the GitHub remote above is never contacted.
    def g3_with_fake_gh(body, want):
        try:
            h, n, _ = check_with_fake_gh(body)
        except Exception:
            return False
        gate = next((x for x in n if x.startswith("gates: ")), "")
        return "G3=PARTIAL(" in gate and want in gate and "G3=PASS" not in gate
    c12 = g3_with_fake_gh("\x7fELF not an executable\n", "gh failed to launch")      # exec error
    c13 = g3_with_fake_gh('#!/bin/sh\ncase "$1" in --version) echo gh; exit 0;; esac\n'
                          'echo "HTTP 502" >&2; exit 1\n', "gh api exited 1")       # api nonzero
    c14 = g3_with_fake_gh('#!/bin/sh\ncase "$1" in --version) echo gh; exit 0;; esac\n'
                          "echo '[{\"number\": 1, \"head\": {\"ref\"'\n", "invalid JSON")  # truncated JSON
    c15 = g3_with_fake_gh('#!/bin/sh\ncase "$1" in --version) /bin/rm -f "$0"; echo gh; exit 0;; esac\n'
                          "echo '[]'\n", "gh failed to launch")                    # vanishes after which()
    c16 = g3_with_fake_gh('#!/bin/sh\ncase "$1" in --version) echo gh; exit 0;; esac\n'
                          'case "$2" in */files*) echo "HTTP 500" >&2; exit 1;; esac\n'
                          "echo '[{\"number\": 5, \"head\": {\"ref\": \"other\"}, \"draft\": true}]'\n",
                          "PR files unread")                                        # pulls ok, files call fails
    # G10 (WO-NEXT): report only. A placeholder or "unknown" model is reported, never held; a named one passes.
    c17 = (g10_state("x\n\nModel: claude-opus-5-5") == "NAMED" and g10_state("x\n\nModel: unknown") == "UNKNOWN"
           and g10_state("x\n\nModel: -") == "PLACEHOLDER" and g10_state("x\n\nModel: t") == "PLACEHOLDER"
           and g10_state("x\n\nModel:") == "MISSING" and g10_state("x\n\nAgent: t") == "MISSING"
           and g10_state("x\n\nModel: grok-4") == "NAMED" and g10_state("x\n\nModel: phi") == "NAMED")
    full = "\nAgent: t\nOperator: t\nSession: none\nBased-on: x\nScope: q.txt\nNot-checked: none"
    run("checkout", "-q", "-b", "g10", "main")
    for i, model in enumerate(("unknown", "-")):
        open(os.path.join(d, f"q{i}.txt"), "w").write("q\n"); run("add", ".")
        subprocess.run(["git", "-C", d, "commit", "-qm", f"q{i}\n{full}\nModel: {model}"], env=env_new, check=True)
    h, n, _ = check_with_fake_gh(GH_NO_PRS, branch="x/y/z")
    gate = next((x for x in n if x.startswith("gates: ")), "")
    c18 = (not any(x.startswith("G10") for x in h) and "G10=REPORT(2 of 2 not named)" in gate
           and not any(x.startswith("G5") for x in h))                # G5 passes, G10 reports, nothing held
    run("checkout", "-q", "-b", "g10b", "main")
    open(os.path.join(d, "r.txt"), "w").write("r\n"); run("add", ".")
    subprocess.run(["git", "-C", d, "commit", "-qm", f"r\n{full}\nModel: grok-4"], env=env_new, check=True)
    h, n, _ = check_with_fake_gh(GH_NO_PRS, branch="x/y/z")
    gate = next((x for x in n if x.startswith("gates: ")), "")
    c19 = not h and "G10=PASS(1 named)" in gate
    ok = [c1, c2, c3, c4, c5, c6, c7, c8, c9, c10, c11, c12, c13, c14, c15, c16, c17, c18, c19]
    print(f"selftest: {len(ok)} checks, {ok.count(False)} failed")
    return 0 if all(ok) else 1


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    p = argparse.ArgumentParser()
    p.add_argument("repo"); p.add_argument("--base", default="main"); p.add_argument("--remote", default="origin")
    p.add_argument("--id-regex"); p.add_argument("--id-assign-regex"); p.add_argument("--no-fetch", action="store_true")
    p.add_argument("--branch", help="branch name when HEAD is detached (CI)")
    a = p.parse_args()
    try:
        holds, notes = check(a.repo, a.base, a.remote, a.id_regex or None, not a.no_fetch, a.branch,
                             a.id_assign_regex or None)
    except RuntimeError as e:
        print("ERROR", e); sys.exit(2)
    print("HOLD" if holds else "PASS")
    for x in holds + notes:
        print(" -", x)
    print(" - G2 CI, G6 repo rules, G7 destructive ops, G8 user decisions: checked by the agent, not here")
    sys.exit(1 if holds else 0)

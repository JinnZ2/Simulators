#!/usr/bin/env python3
"""agent_preflight.py - stdlib + git. Checks AGENT_ROUTINE.md gates G1, G3 (local refs), G4, G5.

  python3 tools/agent_preflight.py REPO [--base main] [--remote origin]
                                   [--id-regex 'GAP-\\d+|NP-\\d+'] [--id-assign-regex '^\\| (GAP-\\d+) \\|']
                                   [--no-fetch] [--branch NAME]
                                   [--assignment-declaration PATH] [--assignment-head REF]
                                   [--assignment-report OUTPUT.json]
  python3 tools/agent_preflight.py --selftest

Prints PASS or HOLD with one line per reason. Exit 0 PASS, 1 HOLD, 2 usage/git error.
Read-only: it fetches, it never commits, rebases or pushes.
The explicit assignment report is an opt-in file write. Legacy ID counts do not
configure semantic/history/authorization assessment. Declarations are never auto-loaded.
"""
import argparse, json, os, re, shutil, subprocess, sys, tempfile
from collections import Counter

from datetime import datetime
import copy, hashlib, itertools
from dataclasses import asdict, dataclass, fields

TRAILERS = ["Agent", "Model", "Session", "Based-on", "Scope", "Not-checked"]
# Commits committed before the routine existed cannot carry its trailers; G5 reports them as
# PRE_ROUTINE instead of HOLD. Source: JinnZ2/JinnZ2#52 (AGENT_ROUTINE.md + this tool) merged at this time.
ROUTINE_SINCE = "2026-12-02T13:37:05+00:00"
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
          routine_since=ROUTINE_SINCE, operator_since=OPERATOR_SINCE, assignment_declaration=None,
          assignment_head="HEAD", assignment_report=None, repository=None, authorization_provider=None,
          evidence_overrides=None, rename_threshold=None):
    holds, notes = [], []
    gates = {"G1": "PASS", "G3": "PASS", "G4": "NOT_CONFIGURED", "G5": "PASS"}
    if fetch:
        # all branch heads, not just base: shallow single-branch clones otherwise see no one else
        git(repo, "fetch", "-q", "--depth", "200", remote, f"+refs/heads/*:refs/remotes/{remote}/*", ok=True)
    head_ref = f"{remote}/{base}" if git(repo, "rev-parse", "-q", "--verify", f"{remote}/{base}", ok=True) else base
    mb = git(repo, "merge-base", "HEAD", head_ref, ok=True)
    tip = git(repo, "rev-parse", head_ref)
    assignment_result = None
    if assignment_declaration is not None or assignment_report is not None:
      assignment_result = audit_assignments(repo, tip, assignment_head, assignment_declaration,
        repository, authorization_provider, evidence_overrides, rename_threshold)
      if assignment_report is not None:
        _write_assignment_report(assignment_report, assignment_result)
      notes.append("G4 assignment-evidence: configuration={}, disposition={}, assessment={}; NOT_CONFIGURED merge policy=VOID".format(
        assignment_result["configuration_status"], assignment_result["gate_disposition"], assignment_result["assessment_status"]))
      if assignment_result["gate_disposition"] == "HOLD":
        holds.append("G4 assignment-evidence HOLD: " + "; ".join(assignment_result["unresolved_fields"] or
          sorted(set(reason for record in assignment_result["records"] for reason in record["unresolved_fields"]))))
    else:
      notes.append("G4 assignment-evidence=NOT_CONFIGURED (no explicit declaration); merge-blocking policy=VOID; legacy counts do not assess semantics/history/authorization")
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
        pre = []
        rs, os_ = datetime.fromisoformat(routine_since), datetime.fromisoformat(operator_since)
        for sha in git(repo, "rev-list", f"{mb}..HEAD").splitlines():
            body = git(repo, "log", "-1", "--format=%B", sha)
            when = datetime.fromisoformat(git(repo, "log", "-1", "--format=%cI", sha).strip())
            if when < rs:
                pre.append(sha[:7])
                continue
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
    notes.append("G4 legacy-count channel=" + gates["G4"] + "; independent of declaration-based assignment evidence")
    if assignment_result is not None:
      gates["G4"] = (assignment_result["gate_disposition"] if assignment_result["configuration_status"] != "NOT_CONFIGURED"
                     else "NOT_CONFIGURED(merge-policy VOID)")
    elif gates["G4"] == "PASS":
      gates["G4"] = "LEGACY_COUNT_PASS(assignment-evidence NOT_CONFIGURED)"
    for g in gates:
        if any(h.startswith(g) for h in holds):
            gates[g] = "HOLD"
    if any(h.startswith("G1") for h in holds):
        gates["G1"] = "HOLD"
    # SIM-AUD-003 (GPT, 2026-12-02): say per gate what ran, so an unconfigured gate can't hide in a PASS
    notes.append("gates: " + ", ".join(f"{g}={v}" for g, v in gates.items()))
    return holds, notes


# WO-M3 is opt-in. Nothing below selects a real repository's section 15 policy.
VOID = "VOID"
ABSENT = "ABSENT"


class _EvidenceWire:
  """Frozen value records with deterministic, JSON-compatible round trips."""

  def to_dict(self):
    return json.loads(json.dumps(asdict(self), sort_keys=True, ensure_ascii=True))

  @classmethod
  def from_dict(cls, value):
    return cls(**copy.deepcopy(value))


@dataclass(frozen=True)
class AssignmentLocation(_EvidenceWire):
  repository: str
  revision: str
  path: str
  blob: str
  structural_locator: object
  lines: object


@dataclass(frozen=True)
class SemanticReference(_EvidenceWire):
  raw: object
  canonical: object
  rule: object
  rule_version: object
  normalizations: object
  extraction_status: str


@dataclass(frozen=True)
class AssignmentBinding(_EvidenceWire):
  namespace: str
  identifier: str
  location: AssignmentLocation
  semantic_reference: SemanticReference
  metadata: object
  raw_record: str
  assignment_lines: object

  @classmethod
  def from_dict(cls, value):
    value = copy.deepcopy(value)
    value["location"] = AssignmentLocation.from_dict(value["location"])
    value["semantic_reference"] = SemanticReference.from_dict(value["semantic_reference"])
    return cls(**value)


@dataclass(frozen=True)
class AssignmentTransition(_EvidenceWire):
  record_schema_version: str
  repository: str
  namespace: str
  identifier: str
  assignment_declaration_reference: object
  declaration_digest: str
  declaration_version: object
  parent_commit: object
  transition_commit: str
  original_assignment_commit: object
  previous_assignment_location: object
  new_assignment_location: object
  previous_semantic_reference: object
  new_semantic_reference: object
  counts_before: object
  counts_after: object
  added_occurrences: object
  removed_occurrences: object
  signed_difference: object
  permitted_cardinality: object
  operation: str
  operation_status: str
  authorization_reference: object
  authorization_status: str
  coverage_status: object
  history_boundary: object
  evidence_references: object
  acquisition_method: str
  gate_disposition: str
  assessment_status: str
  unresolved_fields: object
  assessor: str
  observation_date: str
  # Supporting channels are explicit rather than a collapsed branch-tip verdict.
  previous_bindings: object
  new_bindings: object
  semantic_equivalence: object
  structural_location_changed: object
  occurrence_accounting: str
  complete_binding_changes: object
  raw_diff_evidence: object
  candidate_pairings: object
  selected_pairing: object
  earliest_observed_assignment_commit: object
  current_episode_origin: object
  original_assignment_commit_scope: str
  origin_evidence: object
  episodes: object
  retirement_boundaries: object
  authorization_request: object
  authorization_evidence: object
  authorization_requirement: object
  merge_parents: object
  inherited: bool
  novel_merge_creation: bool
  new_merge_result_creations: object
  merge_parent_evidence: object
  merge_conflict_detected: bool
  winning_parent: str
  claims: object
  precedence_resolution: str
  exclusion_evidence: object


class _AssignmentGit:
  """Read objects, not working-tree files; disable replace objects and diff hooks."""

  def __init__(self, repo, evidence_overrides):
    self.repo = os.fspath(repo)
    self.overrides = evidence_overrides or {}
    if not isinstance(self.overrides, dict):
      raise ValueError("evidence_overrides must be a removal-only mapping")
    unknown = set(self.overrides) - {"unavailable_blobs", "history_incomplete", "reason"}
    if unknown:
      raise ValueError("unsupported evidence override: " + ", ".join(sorted(unknown)))
    unavailable = self.overrides.get("unavailable_blobs", [])
    if not isinstance(unavailable, list) or any(
        not isinstance(x, (list, tuple)) or len(x) != 2 or
        not all(isinstance(v, str) for v in x) for x in unavailable):
      raise ValueError("unavailable_blobs must contain [full revision, path] pairs")
    if "history_incomplete" in self.overrides and not isinstance(self.overrides["history_incomplete"], bool):
      raise ValueError("history_incomplete must be a boolean")
    self.unavailable = set(tuple(x) for x in unavailable)
    self.tree_cache, self.blob_cache = {}, {}
    self.env = dict(os.environ, GIT_NO_REPLACE_OBJECTS="1", GIT_OPTIONAL_LOCKS="0")

  def run(self, *args, **kwargs):
    result = subprocess.run(
      ["git", "--no-pager", "-C", self.repo, "-c", "core.quotepath=false",
       "-c", "diff.external=", *args], capture_output=True, env=self.env)
    if result.returncode and not kwargs.get("optional", False):
      raise RuntimeError("local git {}: {}".format(" ".join(args),
                         result.stderr.decode("utf-8", "replace").strip()))
    return result.stdout if not result.returncode else None

  def text(self, *args, **kwargs):
    raw = self.run(*args, **kwargs)
    return raw.decode("utf-8", "surrogateescape") if raw is not None else None

  def resolve(self, ref):
    # --end-of-options prevents an input ref from becoming a Git option.
    return self.text("rev-parse", "--verify", "--end-of-options", str(ref) + "^{commit}").strip()

  def tree(self, revision):
    if revision not in self.tree_cache:
      raw = self.run("ls-tree", "-rz", "--full-tree", revision, optional=True)
      if raw is None:
        self.tree_cache[revision] = None
      else:
        tree = {}
        for row in raw.split(b"\0"):
          if row:
            header, path = row.split(b"\t", 1)
            mode, kind, oid = header.decode("ascii").split()
            tree[path.decode("utf-8", "surrogateescape")] = (mode, kind, oid)
        self.tree_cache[revision] = tree
    return self.tree_cache[revision]

  def blob(self, revision, path):
    if (revision, path) in self.unavailable:
      return VOID
    tree = self.tree(revision)
    if tree is None:
      return VOID
    entry = tree.get(path)
    if entry is None:
      return ABSENT
    if entry[1] != "blob" or entry[0] == "120000":
      # A declared symlink is not followed into the host filesystem.
      return VOID
    oid = entry[2]
    if oid not in self.blob_cache:
      self.blob_cache[oid] = self.run("cat-file", "blob", oid, optional=True)
    raw = self.blob_cache[oid]
    if raw is None:
      return VOID
    return raw


def _declared(value):
  return value is not None and value != VOID and value != ABSENT


def _unique_json_object(pairs):
  result = {}
  for key, value in pairs:
    if key in result:
      raise ValueError("duplicate JSON declaration key: " + key)
    result[key] = value
  return result


def _invalid_json_constant(value):
  raise ValueError("non-JSON declaration constant: " + value)


def _compile_declaration(raw):
  """Validate wire syntax without supplying absent authoritative policy."""
  data = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_json_object,
                    parse_constant=_invalid_json_constant)
  if not isinstance(data, dict) or data.get("schema_version") != "1":
    raise ValueError("declaration schema_version must be '1'")
  if (not isinstance(data.get("version"), str) or not data["version"] or
      not _declared(data.get("version")) or not _declared(data.get("provenance")) or
      not isinstance(data["provenance"], (str, dict)) or not data["provenance"]):
    raise ValueError("declaration version and provenance are required")
  namespaces = data.get("namespaces")
  if not isinstance(namespaces, list) or not namespaces:
    raise ValueError("namespaces must be a nonempty list")
  seen, compiled = set(), []
  regex_fields = ("identifier_pattern", "assignment_pattern", "record_start_pattern",
                  "semantic_pattern", "metadata_pattern", "reference_pattern")
  for source in namespaces:
    if not isinstance(source, dict) or not isinstance(source.get("namespace"), str) or not source["namespace"]:
      raise ValueError("each namespace needs a literal namespace")
    ns = copy.deepcopy(source)
    if ns["namespace"] in seen:
      raise ValueError("duplicate namespace declaration: " + ns["namespace"])
    seen.add(ns["namespace"])
    for name in ("paths", "exclude"):
      if name in ns and _declared(ns[name]):
        if not isinstance(ns[name], list) or not all(isinstance(p, str) and p and
            not p.startswith("/") and ".." not in p.split("/") for p in ns[name]):
          raise ValueError(name + " must be a list of repository-relative globs")
    ns["_regex"] = {}
    for name in regex_fields:
      value = ns.get(name)
      if _declared(value):
        if not isinstance(value, str):
          raise ValueError(name + " must be a regex string or absent")
        rx = re.compile(value, re.MULTILINE)
        if rx.search("") is not None:
          raise ValueError(name + " must not match empty input")
        ns["_regex"][name] = rx
    for pattern, group_name, implicit in (
        ("assignment_pattern", "id_group", None),
        ("semantic_pattern", "semantic_group", None),
        ("record_start_pattern", None, 1)):
      rx = ns["_regex"].get(pattern)
      group = ns.get(group_name) if group_name else implicit
      if rx is not None and _declared(group):
        if not isinstance(group, (int, str)) or isinstance(group, bool):
          raise ValueError("invalid capture group for " + pattern)
        if isinstance(group, int) and (group < 0 or group > rx.groups):
          raise ValueError("capture group out of range for " + pattern)
        if isinstance(group, str) and group not in rx.groupindex:
          raise ValueError("unknown capture group for " + pattern)
    if _declared(ns.get("normalizations")):
      # There is deliberately no implementation-defined semantic transformation.
      if ns["normalizations"] != []:
        raise ValueError("unsupported normalization; only explicit [] selects literal identity")
    cardinality = ns.get("cardinality")
    if _declared(cardinality):
      if not isinstance(cardinality, dict):
        raise ValueError("cardinality must be a mapping")
      for key in ("min", "max"):
        val = cardinality.get(key)
        if _declared(val) and (not isinstance(val, int) or isinstance(val, bool) or val < 0):
          raise ValueError("cardinality bounds must be nonnegative integers or VOID")
      if isinstance(cardinality.get("min"), int) and isinstance(cardinality.get("max"), int) and cardinality["min"] > cardinality["max"]:
        raise ValueError("cardinality min exceeds max")
    authorization = ns.get("authorization")
    if _declared(authorization):
      if not isinstance(authorization, dict) or not all(isinstance(k, str) and
          v in ("REQUIRED", "NOT_REQUIRED", "PERMITTED_WITHOUT_AUTHORIZATION", VOID)
          for k, v in authorization.items()):
        raise ValueError("authorization must map operations to explicit policy strings")
    history = ns.get("history")
    if _declared(history) and (not isinstance(history, dict) or
        history.get("scope") != "ALL_AVAILABLE" or history.get("required") is not True):
      raise ValueError("only explicit history ALL_AVAILABLE/required true is supported")
    reuse = ns.get("reuse_permission", VOID)
    if _declared(reuse) and reuse not in ("PERMITTED", "PROHIBITED", "REQUIRED_AUTHORIZATION"):
      raise ValueError("unsupported reuse_permission")
    compiled.append(ns)
  return data, compiled


def _path_matches(path, patterns):
  """POSIX repository globs: * does not cross /; ** does."""
  if not isinstance(patterns, list):
    return False
  for pattern in patterns:
    parts, out, index = pattern, "", 0
    while index < len(parts):
      char = parts[index]
      if char == "*":
        if index + 1 < len(parts) and parts[index + 1] == "*":
          index += 1
          if index + 1 < len(parts) and parts[index + 1] == "/":
            out += "(?:.*/)?"
            index += 1
          else:
            out += ".*"
        else:
          out += "[^/]*"
      elif char == "?":
        out += "[^/]"
      else:
        out += re.escape(char)
      index += 1
    if re.fullmatch(out, path):
      return True
  return False


def _in_assignment_scope(path, ns):
  return (_path_matches(path, ns.get("paths", [])) and
          not _path_matches(path, ns.get("exclude", [])))


def _acquire_assignment_blobs(acquisition, revisions, namespaces, declaration_path):
  """Measure blob availability independently of assignment extraction syntax."""
  evidence = {"scope": "DECLARED_ASSIGNMENT_PATHS_EXCLUDING_DECLARATION",
              "revisions": sorted(set(revisions)), "required_blob_reads": [],
              "unavailable": [], "status": "COMPLETE"}
  for ns in namespaces:
    if not isinstance(ns.get("paths"), list) or not isinstance(ns.get("exclude"), list):
      evidence["unavailable"].append({"namespace": ns["namespace"], "reason": "path/exclusion scope unavailable"})
  for revision in evidence["revisions"]:
    tree = acquisition.tree(revision)
    if tree is None:
      evidence["unavailable"].append({"revision": revision, "path": VOID, "reason": "tree unavailable"})
      continue
    for path, entry in sorted(tree.items()):
      owners = [ns["namespace"] for ns in namespaces if _in_assignment_scope(path, ns)]
      if path == declaration_path or not owners:
        continue
      raw = acquisition.blob(revision, path)
      item = {"revision": revision, "path": path, "blob": entry[2], "namespaces": owners,
              "status": "AVAILABLE" if isinstance(raw, bytes) else "UNAVAILABLE"}
      evidence["required_blob_reads"].append(item)
      if not isinstance(raw, bytes):
        evidence["unavailable"].append(dict(item, reason="required blob unavailable"))
  if evidence["unavailable"] or not evidence["revisions"]:
    evidence["status"] = "UNAVAILABLE"
  return evidence


def _line_at(text, offset):
  return text.count("\n", 0, offset) + 1


def _anchor(repository, revision, path, oid, locator, lines):
  return AssignmentLocation(repository, revision, path, oid, locator, lines).to_dict()


def _parse_assignment_state(acquisition, revision, ns, repository, declaration_path, namespaces=()):
  state = {"assignments": {}, "references": {}, "exclusions": [], "files": [],
           "unavailable_files": [], "errors": [], "identifiers_complete": True,
           "semantics_complete": True, "references_complete": True}
  rx = ns["_regex"]
  assignment = rx.get("assignment_pattern")
  configured = assignment is not None and _declared(ns.get("id_group"))
  if not configured or not isinstance(ns.get("paths"), list) or not isinstance(ns.get("exclude"), list):
    state["identifiers_complete"] = False
    state["errors"].append("assignment pattern/group or explicit path/exclusion scope unavailable")
  if (rx.get("semantic_pattern") is None or not _declared(ns.get("semantic_group")) or
      not _declared(ns.get("semantic_rule_version")) or ns.get("normalizations") != [] or
      rx.get("record_start_pattern") is None):
    state["semantics_complete"] = False
  tree = acquisition.tree(revision)
  if tree is None:
    state["identifiers_complete"] = state["references_complete"] = False
    state["unavailable_files"].append({"revision": revision, "path": VOID, "reason": "tree unavailable"})
    return state
  for path, entry in sorted(tree.items()):
    if path == declaration_path:
      continue
    active = _in_assignment_scope(path, ns)
    excluded = _path_matches(path, ns.get("exclude", []))
    # Out-of-scope artifacts are reference evidence, never active assignments.
    if not active and rx.get("reference_pattern") is None:
      continue
    if active:
      state["files"].append(path)
    raw = acquisition.blob(revision, path)
    if raw == VOID or raw == ABSENT:
      missing = {"revision": revision, "path": path, "blob": entry[2], "reason": "required blob unavailable"}
      if active:
        state["identifiers_complete"] = False
        state["unavailable_files"].append(missing)
      state["references_complete"] = False
      continue
    try:
      text = raw.decode("utf-8")
    except UnicodeDecodeError:
      if active:
        state["identifiers_complete"] = False
        state["unavailable_files"].append({"revision": revision, "path": path, "blob": entry[2],
                                           "reason": "declared text is not UTF-8"})
        state["references_complete"] = False
        continue
      # Outside assignment scope, byte-preserving reference evidence may still
      # be recovered without pretending binary data is a semantic record.
      text = raw.decode("utf-8", "surrogateescape")
    assigned_ranges = []
    if active and configured:
      starts = list(rx["record_start_pattern"].finditer(text)) if rx.get("record_start_pattern") else []
      # Missing boundaries cannot be invented. Counts still come from assignment regex.
      segments = [(m.start(), starts[i + 1].start() if i + 1 < len(starts) else len(text),
                   m.group(1)) for i, m in enumerate(starts)]
      matches = list(assignment.finditer(text))
      for match in matches:
        identifier = match.group(ns["id_group"])
        if identifier is None or not identifier or (rx.get("identifier_pattern") is not None and
            rx["identifier_pattern"].fullmatch(identifier) is None):
          state["identifiers_complete"] = False
          state["errors"].append("ambiguous identifier extraction at " + path)
          continue
        bounds = [x for x in segments if x[0] <= match.start() < x[1]]
        if len(bounds) == 1:
          start, end, locator = bounds[0]
        else:
          start, end, locator = match.start(), match.end(), VOID
          state["semantics_complete"] = False
          state["errors"].append("assignment lacks declared complete record boundary at " + path)
        record = text[start:end]
        assignment_in_record = list(assignment.finditer(record))
        semantic_rx = rx.get("semantic_pattern")
        semantics = list(semantic_rx.finditer(record)) if semantic_rx is not None and bounds else []
        semantic_raw = VOID
        semantic_available = False
        if len(semantics) == 1 and _declared(ns.get("semantic_group")):
          semantic_raw = semantics[0].group(ns["semantic_group"])
          if semantic_raw is None:
            semantic_raw = VOID
          else:
            semantic_available = True
        if len(assignment_in_record) != 1 or not semantic_available:
          state["semantics_complete"] = False
        normalizations = ns.get("normalizations", VOID)
        canonical = semantic_raw if normalizations == [] else VOID
        semantic = SemanticReference(semantic_raw, canonical, ns.get("semantic_pattern", VOID),
                                     ns.get("semantic_rule_version", VOID), normalizations,
                                     "AVAILABLE" if semantic_available else "UNAVAILABLE")
        metadata_rx = rx.get("metadata_pattern")
        metadata = ([m.group(1) if metadata_rx.groups else m.group(0)
                     for m in metadata_rx.finditer(record)] if metadata_rx else VOID)
        first = _line_at(text, start)
        last = _line_at(text, end - 1) if end > start else first
        binding = AssignmentBinding(
          ns["namespace"], identifier,
          AssignmentLocation(repository, revision, path, entry[2], locator, [first, last]),
          semantic, metadata, record,
          [_line_at(text, match.start()), _line_at(text, max(match.start(), match.end() - 1))]).to_dict()
        state["assignments"].setdefault(identifier, []).append(binding)
        assigned_ranges.append((start, end))
    reference_rx = rx.get("reference_pattern")
    # A peer namespace's active assignment record is not a reference artifact
    # for this namespace. Keep ordinary references and excluded historical
    # quotations: only actual assignment ranges in active peer scope qualify.
    peer_ranges = []
    if not active and reference_rx:
      for peer in namespaces:
        if peer["namespace"] == ns["namespace"] or not _in_assignment_scope(path, peer):
          continue
        peer_assignment = peer["_regex"].get("assignment_pattern")
        if peer_assignment is None or not _declared(peer.get("id_group")):
          continue
        peer_start = peer["_regex"].get("record_start_pattern")
        starts = list(peer_start.finditer(text)) if peer_start else []
        segments = [(m.start(), starts[i + 1].start() if i + 1 < len(starts) else len(text))
                    for i, m in enumerate(starts)]
        for match in peer_assignment.finditer(text):
          bounds = [span for span in segments if span[0] <= match.start() < span[1]]
          peer_ranges.extend(bounds or [(match.start(), match.end())])
    if reference_rx:
      referenced = []
      for match in reference_rx.finditer(text):
        if active and any(start <= match.start() < end for start, end in assigned_ranges):
          continue
        if any(start <= match.start() < end for start, end in peer_ranges):
          continue
        identifier = match.group(1) if reference_rx.groups else match.group(0)
        if identifier:
          referenced.append(identifier)
      if referenced:
        evidence = {"kind": "reference artifact", "location": _anchor(repository, revision, path,
                    entry[2], VOID, [1, max(1, len(text.splitlines()))]), "raw": text,
                    "reference_pattern": ns.get("reference_pattern"), "excluded": excluded,
                    "exclusion_patterns": [p for p in ns.get("exclude", []) if _path_matches(path, [p])],
                    "asserted_dates": re.findall(r"\b\d{4}-\d{2}-\d{2}\b", text),
                    "assignment_like_occurrences": len(list(assignment.finditer(text))) if assignment else VOID}
        for identifier in sorted(set(referenced)):
          artifact = copy.deepcopy(evidence)
          artifact["identifier_occurrences"] = referenced.count(identifier)
          state["references"].setdefault(identifier, []).append(artifact)
        if excluded:
          state["exclusions"].append(evidence)
  return state


def _binding_key(binding, metadata=False):
  location, semantic = binding["location"], binding["semantic_reference"]
  result = [location["path"], location["structural_locator"], semantic["canonical"]]
  if metadata:
    result.append(binding["metadata"])
  return json.dumps(result, sort_keys=True, ensure_ascii=True)


def _location_key(binding):
  loc = binding["location"]
  return loc["path"], loc["structural_locator"]


def _reference_key(evidence):
  # Revision and line shifts are evidence changes, not new references by themselves.
  return json.dumps([evidence["location"]["path"], evidence["raw"],
                     evidence["identifier_occurrences"]], sort_keys=True)


def _complete_changes(before, after):
  remaining = list(after)
  removed = []
  for binding in before:
    index = next((i for i, other in enumerate(remaining) if _binding_key(binding) == _binding_key(other)), None)
    if index is None:
      removed.append(binding)
    else:
      remaining.pop(index)
  return {"removed": removed, "added": remaining,
          "accounting": "COMPLETE_BINDING_COLLECTIONS", "includes_metadata": False}


def _all_candidate_pairings(before, after):
  # Only a unique declared structural slot fixes a pairing. Local keys alone,
  # referent similarity, occurrence order, and Git rename hints never do.
  fixed, old, new = [], list(before), list(after)
  old_counts, new_counts = Counter(_location_key(b) for b in old), Counter(_location_key(b) for b in new)
  for binding in list(old):
    location = _location_key(binding)
    if old_counts[location] == 1 and new_counts[location] == 1:
      counterpart = next(b for b in new if _location_key(b) == location)
      fixed.append({"previous": binding, "new": counterpart})
      old.remove(binding)
      new.remove(counterpart)
  candidates = []
  if len(old) <= len(new):
    for indices in itertools.permutations(range(len(new)), len(old)):
      pairs = fixed + [{"previous": binding, "new": new[index]} for binding, index in zip(old, indices)]
      pairs += [{"previous": ABSENT, "new": binding} for i, binding in enumerate(new) if i not in indices]
      candidates.append(pairs)
  else:
    for indices in itertools.permutations(range(len(old)), len(new)):
      pairs = fixed + [{"previous": old[index], "new": binding} for binding, index in zip(new, indices)]
      pairs += [{"previous": binding, "new": ABSENT} for i, binding in enumerate(old) if i not in indices]
      candidates.append(pairs)
  return candidates


def _classify_bindings(before, after, ns, reference_changed, evidence_complete):
  pairings, selected = [], VOID
  if not evidence_complete:
    return VOID, VOID, VOID, pairings, selected
  cardinality = ns.get("cardinality")
  maximum = cardinality.get("max") if isinstance(cardinality, dict) else None
  semantics_known = all(b["semantic_reference"]["extraction_status"] == "AVAILABLE" and
                        b["semantic_reference"]["normalizations"] == [] and
                        _declared(b["semantic_reference"]["rule_version"]) and
                        b["location"]["structural_locator"] != VOID for b in before + after)
  if maximum is not None and isinstance(maximum, int) and len(after) > maximum:
    pairings = _all_candidate_pairings(before, after) if before and after else []
    return "DUPLICATE", VOID, VOID, pairings, selected
  if not semantics_known:
    return VOID, VOID, VOID, pairings, selected
  if not before and after:
    return "CREATE", ABSENT, ABSENT, pairings, selected
  if before and not after:
    return "DELETE", ABSENT, ABSENT, pairings, selected
  if len(before) != len(after):
    pairings = _all_candidate_pairings(before, after)
    if len(pairings) > 1:
      return "AMBIGUOUS_TRANSITION", VOID, VOID, pairings, VOID
    return ("MULTIPLICITY_REDUCTION" if len(before) > len(after) else "CREATE"), VOID, VOID, pairings, pairings[0]
  if not before:
    return ("REFERENCE_ONLY" if reference_changed else "NO_CHANGE"), "SAME", False, pairings, selected
  # Exact collections require no arbitrary occurrence pairing. Multiplicity remains intact.
  same_bindings = Counter(_binding_key(b) for b in before) == Counter(_binding_key(b) for b in after)
  if same_bindings:
    same_metadata = Counter(_binding_key(b, True) for b in before) == Counter(_binding_key(b, True) for b in after)
    return ("METADATA_CHANGE" if not same_metadata else
            "REFERENCE_ONLY" if reference_changed else "NO_CHANGE"), "SAME", False, pairings, selected
  pairings = _all_candidate_pairings(before, after)
  if len(pairings) != 1:
    return "AMBIGUOUS_TRANSITION", VOID, VOID, pairings, VOID
  selected = pairings[0]
  semantic_changed = any(p["previous"]["semantic_reference"]["canonical"] !=
                         p["new"]["semantic_reference"]["canonical"] for p in selected)
  location_changed = any(_location_key(p["previous"]) != _location_key(p["new"]) for p in selected)
  operation = ("RELOCATE_AND_REASSIGN" if semantic_changed and location_changed else
               "REASSIGN" if semantic_changed else "RELOCATE" if location_changed else "NO_CHANGE")
  return operation, "CHANGED" if semantic_changed else "SAME", location_changed, pairings, selected


def _acquire_diff(acquisition, parent, revision, ns, before, after, rename_threshold):
  options = ["--no-renames"] if rename_threshold is None else ["--find-renames={}%".format(rename_threshold)]
  paths = sorted(set(before["files"] + after["files"]))
  evidence = {"parent": parent, "revision": revision, "rename_threshold": rename_threshold,
              "patch": "", "name_status": "", "accounting": "RAW_DIFF_ASSIGNMENT_MATCHES",
              "complete_state_file_copy_candidates": [], "complete_state_file_rename_candidates": []}
  parent_tree, child_tree = acquisition.tree(parent), acquisition.tree(revision)
  if parent_tree is not None and child_tree is not None:
    for destination in after["files"]:
      if destination not in parent_tree:
        for source in before["files"]:
          if source != destination and parent_tree[source][2] == child_tree[destination][2]:
            kind = "copy" if source in child_tree else "rename"
            evidence["complete_state_file_" + kind + "_candidates"].append({
              "previous": {"revision": parent, "path": source, "blob": parent_tree[source][2]},
              "new": {"revision": revision, "path": destination, "blob": child_tree[destination][2]},
              "acquisition": "COMPLETE_TREE_IDENTICAL_BLOB_DISCOVERY_ONLY", "causal_operation_proven": False})
  if evidence["complete_state_file_copy_candidates"]:
    # Separate discovery channel: preserve genuine Git C100 evidence where a
    # copy can be discovered. It never substitutes for complete child counts,
    # never enables baseline rename accounting, and is not an authority claim.
    copy_options = ["--no-ext-diff", "--no-textconv", "--find-copies=100%", "--find-copies-harder", "--diff-filter=C"]
    copy_patch = acquisition.text("diff", "--no-color", "--unified=0", *copy_options,
                                  parent, revision, "--", *paths, optional=True)
    copy_names = acquisition.text("diff", "--name-status", "-z", *copy_options,
                                  parent, revision, "--", *paths, optional=True)
    evidence["git_copy_discovery"] = {"patch": copy_patch if copy_patch is not None else VOID,
      "name_status": copy_names if copy_names is not None else VOID,
      "acquisition": "INDEPENDENT_GIT_COPY_DISCOVERY_DIAGNOSTIC_ONLY", "affects_assignment_accounting": False}
  if not paths:
    return evidence, Counter(), Counter()
  patch = acquisition.text("diff", "--no-ext-diff", "--no-textconv", "--no-color", "--unified=0",
                           *options, parent, revision, "--", *paths, optional=True)
  names = acquisition.text("diff", "--no-ext-diff", "--no-textconv", "--name-status", "-z",
                           *options, parent, revision, "--", *paths, optional=True)
  evidence.update(patch=patch if patch is not None else VOID,
                  name_status=names if names is not None else VOID)
  if patch is None:
    return evidence, VOID, VOID
  added, removed = [], []
  for line in patch.splitlines():
    if line.startswith("+") and not line.startswith("+++"):
      added.append(line[1:])
    elif line.startswith("-") and not line.startswith("---"):
      removed.append(line[1:])
  rx = ns["_regex"].get("assignment_pattern")
  if rx is None or not _declared(ns.get("id_group")):
    return evidence, VOID, VOID
  grab = lambda lines: Counter(m.group(ns["id_group"]) for m in rx.finditer("\n".join(lines)))
  return evidence, grab(added), grab(removed)


def _scoped_bindings(bindings, complete):
  if not complete:
    return VOID
  if not bindings:
    return ABSENT
  return [{"path": b["location"]["path"],
           "structural_locator": b["location"]["structural_locator"],
           "semantic_reference": b["semantic_reference"]["raw"]} for b in bindings]


def _scope_equal(left, right):
  if isinstance(left, list) and isinstance(right, list):
    return Counter(json.dumps(v, sort_keys=True) for v in left) == Counter(json.dumps(v, sort_keys=True) for v in right)
  return left == right


def _git_authorization_references(acquisition, revision, repository):
  """Pointers and trailers are retained as assertions, never as trust roots."""
  evidence = []
  raw_commit = acquisition.text("cat-file", "-p", revision, optional=True) or ""
  body = raw_commit.split("\n\n", 1)[1] if "\n\n" in raw_commit else ""
  for match in re.finditer(r"^(Authorization-Ref|Authorization-Reference):[ \t]*(.+)$", body, re.MULTILINE | re.IGNORECASE):
    reference = match.group(2)
    item = {"reference": reference, "revision": revision, "trailer": match.group(1),
            "raw": match.group(0), "authority": VOID, "source": "Git commit assertion"}
    tree = acquisition.tree(revision) or {}
    if reference in tree:
      raw = acquisition.blob(revision, reference)
      item["location"] = _anchor(repository, revision, reference, tree[reference][2], VOID,
                                [1, len(raw.decode("utf-8", "replace").splitlines())] if isinstance(raw, bytes) else VOID)
      item["raw_artifact"] = raw.decode("utf-8", "replace") if isinstance(raw, bytes) else VOID
    evidence.append(item)
  for path, entry in sorted((acquisition.tree(revision) or {}).items()):
    raw = acquisition.blob(revision, path)
    if not isinstance(raw, bytes):
      continue
    text = raw.decode("utf-8", "replace")
    for match in re.finditer(r"^authorization-reference:[ \t]*(.+)$", text, re.MULTILINE | re.IGNORECASE):
      evidence.append({"reference": match.group(1), "authority": VOID,
                       "source": "Git artifact assertion", "raw": match.group(0),
                       "location": _anchor(repository, revision, path, entry[2], VOID,
                                          [_line_at(text, match.start()), _line_at(text, match.end() - 1)])})
  return evidence


def _verify_authorization(provider, request, carried):
  evidence = {"acquisition_status": "UNAVAILABLE", "authority": VOID, "integrity": VOID,
              "validity": VOID, "decision": VOID, "git_assertions": carried}
  reference = ([e["reference"] for e in carried] if len(carried) > 1 else
               carried[0]["reference"] if carried else ABSENT)
  if provider is None:
    return reference, VOID, evidence
  if not callable(provider):
    evidence["error"] = "authorization_provider is not callable"
    return reference, VOID, evidence
  try:
    response = provider(copy.deepcopy(request))
    # Verifier results must themselves be losslessly serializable evidence.
    response = json.loads(json.dumps(response, sort_keys=True, ensure_ascii=True))
  except Exception as error:
    evidence["error"] = "verifier acquisition failed: " + type(error).__name__
    return reference, VOID, evidence
  if not isinstance(response, dict):
    evidence["error"] = "verifier returned no evidence mapping"
    return reference, VOID, evidence
  evidence["verifier_response"] = response
  for key in ("acquisition_status", "issuer", "authority", "trust_root", "integrity", "validity", "decision", "scope"):
    evidence[key] = response.get(key, VOID)
  reference = response.get("reference", reference)
  independently_verified = (
    response.get("acquisition_status") == "AVAILABLE" and
    response.get("authority") == "VERIFIED" and
    response.get("integrity") == "VERIFIED" and response.get("validity") == "VALID" and
    isinstance(response.get("issuer"), str) and response["issuer"] not in ("", VOID, ABSENT) and
    isinstance(response.get("trust_root"), str) and response["trust_root"] not in ("", VOID, ABSENT) and
    _declared(reference) and reference != "")
  if not independently_verified:
    return reference, VOID, evidence
  scope = response.get("scope")
  required = ("repository", "namespace", "identifier", "previous", "new", "operation", "revision")
  # Unknown observations do not demonstrate a receipt's wrong scope. Preserve
  # the independently acquired artifact, but leave its applicability VOID.
  if request["previous"] == VOID or request["new"] == VOID or request["operation"] == VOID:
    evidence["applicability"] = VOID
    return reference, VOID, evidence
  if not isinstance(scope, dict) or any(k not in scope for k in required):
    evidence["scope_mismatches"] = [k for k in required if not isinstance(scope, dict) or k not in scope]
    return reference, "INVALID_SCOPE", evidence
  mismatches = [key for key in required if not _scope_equal(scope[key], request[key])]
  evidence["scope_mismatches"] = mismatches
  if mismatches:
    return reference, "INVALID_SCOPE", evidence
  if response.get("decision") == "DENY":
    return reference, "EXPLICITLY_DENIED", evidence
  if response.get("decision") == "ALLOW":
    return reference, "VERIFIED", evidence
  return reference, VOID, evidence


def _unique_evidence(items):
  by_key = {}
  for item in items:
    by_key[json.dumps(item, sort_keys=True, ensure_ascii=True)] = item
  return [by_key[key] for key in sorted(by_key)]


def _history_for_identifier(order, parents, states, namespace, identifier, graph_complete):
  """Propagate all parent evidence, never selecting a privileged merge parent."""
  histories, ancestors = {}, {}
  chronology = {revision: i for i, revision in enumerate(order)}
  for revision in order:
    ancestor_set = set()
    for parent in parents[revision]:
      ancestor_set.add(parent)
      ancestor_set.update(ancestors.get(parent, set()))
    ancestors[revision] = ancestor_set
    state = states[(revision, namespace)]
    current = state["assignments"].get(identifier, [])
    prior = [histories[p] for p in parents[revision] if p in histories]
    available_parents = [states[(p, namespace)] for p in parents[revision] if (p, namespace) in states]
    origins = _unique_evidence([origin for h in prior for origin in h["origin_evidence"]])
    earliest = _unique_evidence([origin for h in prior for origin in h["earliest_observed_evidence"]])
    episodes_by_origin = {}
    for h in prior:
      for episode in h["episodes"]:
        key = episode.get("episode_key", episode["origin_commit"])
        if key not in episodes_by_origin:
          episodes_by_origin[key] = copy.deepcopy(episode)
        else:
          old = episodes_by_origin[key]
          old["bindings"] = _unique_evidence(old["bindings"] + episode["bindings"])
          old["retirement_boundaries"] = sorted(set(old["retirement_boundaries"] + episode["retirement_boundaries"]), key=chronology.get)
    active_origins = sorted(set(origin for h in prior for origin in h["active_episode_origins"]))
    complete = (graph_complete and state["identifiers_complete"] and all(h["complete"] for h in prior)
                and len(available_parents) == len(parents[revision]))
    assignment_evidence = {"revision": revision, "namespace": namespace, "identifier": identifier,
                           "bindings": copy.deepcopy(current), "kind": "demonstrable assignment"}
    if current and state["identifiers_complete"]:
      if not earliest:
        earliest = [assignment_evidence]
      # A first observed binding is not necessarily a demonstrated origin.
      if not origins and complete:
        origins = [assignment_evidence]
      parent_has_assignment = any(s["assignments"].get(identifier) for s in available_parents)
      if not parent_has_assignment:
        active_origins = [revision]
        episode_demonstrated = (state["identifiers_complete"] and
          ((bool(parents[revision]) and len(available_parents) == len(parents[revision]) and
            all(s["identifiers_complete"] for s in available_parents)) or
           (not parents[revision] and graph_complete)))
        episodes_by_origin[revision] = {"origin_commit": revision if episode_demonstrated else VOID,
          "earliest_observed_commit": revision, "bindings": copy.deepcopy(current),
          "episode_key": revision, "retirement_boundaries": [],
          "origin_status": "DEMONSTRATED" if episode_demonstrated else "OBSERVED_ONLY"}
        # Observed-only episodes must remain addressable without a false origin.
        if not complete:
          episodes_by_origin[revision]["episode_key"] = revision
      else:
        for key in active_origins:
          if key in episodes_by_origin:
            episodes_by_origin[key]["bindings"] = _unique_evidence(episodes_by_origin[key]["bindings"] + current)
    elif not current and state["identifiers_complete"]:
      for key in active_origins:
        if key in episodes_by_origin:
          episode = episodes_by_origin[key]
          episode["retirement_boundaries"] = sorted(set(episode["retirement_boundaries"] + [revision]), key=chronology.get)
      active_origins = []
    # Keep only DAG-minimal lifetime origins, but retain all incomparable origins.
    origins = [o for o in origins if not any(other["revision"] in ancestors.get(o["revision"], set())
                                            for other in origins if other["revision"] != o["revision"])]
    earliest = [o for o in earliest if not any(other["revision"] in ancestors.get(o["revision"], set())
                                              for other in earliest if other["revision"] != o["revision"])]
    original = origins[0]["revision"] if complete and len(origins) == 1 else ABSENT if complete and not earliest else VOID
    earliest_commit = earliest[0]["revision"] if len(earliest) == 1 else (
      [o["revision"] for o in earliest] if earliest else ABSENT if complete else VOID)
    episodes = [episodes_by_origin[k] for k in sorted(episodes_by_origin, key=chronology.get)]
    active_demonstrated = [episodes_by_origin[key]["origin_commit"] for key in active_origins
                          if key in episodes_by_origin and episodes_by_origin[key]["origin_commit"] != VOID]
    current_episode_origin = (active_demonstrated[0] if len(active_origins) == len(active_demonstrated) == 1 else
      active_demonstrated if active_origins and len(active_origins) == len(active_demonstrated) else
      ABSENT if state["identifiers_complete"] and not current else VOID)
    histories[revision] = {"complete": complete, "original_assignment_commit": original,
      "earliest_observed_assignment_commit": earliest_commit, "origin_evidence": origins,
      "earliest_observed_evidence": earliest, "episodes": episodes,
      "active_episode_origins": active_origins,
      "current_episode_origin": current_episode_origin,
      "retirement_boundaries": sorted(set(r for e in episodes for r in e["retirement_boundaries"]), key=chronology.get)}
  return histories


def _unknown_transition(repository, namespace, parent, revision, declaration, digest, reason):
  value = {field.name: VOID for field in fields(AssignmentTransition)}
  value.update(record_schema_version="1", repository=repository, namespace=namespace,
    identifier=VOID, parent_commit=parent, transition_commit=revision,
    assignment_declaration_reference=declaration, declaration_digest=digest,
    operation=VOID, operation_status="NOT_CONFIGURED", authorization_reference=ABSENT,
    authorization_status=VOID, coverage_status={"before": "NOT_CONFIGURED", "after": "NOT_CONFIGURED",
      "semantics": "UNAVAILABLE", "history": "NOT_CONFIGURED", "authorization": "UNAVAILABLE"},
    history_boundary="NOT_CONFIGURED",
    gate_disposition=VOID, assessment_status="NOT_CONFIGURED", unresolved_fields=[reason],
    assessor="agent_preflight.py/WO-M3", observation_date=VOID,
    acquisition_method="LOCAL_GIT_COMPLETE_BLOBS_AND_PARENT_CHILD_DAG",
    occurrence_accounting="RAW_DIFF_ASSIGNMENT_MATCHES", candidate_pairings=[],
    merge_parents=[], inherited=False, novel_merge_creation=False,
    merge_conflict_detected=False, evidence_references=[], claims=[], exclusion_evidence=[],
    original_assignment_commit_scope="IDENTIFIER_LIFETIME_WITHIN_DECLARED_NAMESPACE")
  return AssignmentTransition(**value).to_dict()


def _build_assignment_transition(acquisition, repository, declaration, declaration_reference,
    digest, ns, identifier, parent, revision, merge_parents, before_state, after_state, states,
    history, history_boundary, diff, additions, removals, provider, carried):
  before = before_state["assignments"].get(identifier, [])
  after = after_state["assignments"].get(identifier, [])
  before_complete, after_complete = before_state["identifiers_complete"], after_state["identifiers_complete"]
  complete = before_complete and after_complete
  semantic_complete = before_state["semantics_complete"] and after_state["semantics_complete"]
  previous_refs = before_state["references"].get(identifier, [])
  new_refs = after_state["references"].get(identifier, [])
  reference_changed = Counter(_reference_key(e) for e in previous_refs) != Counter(_reference_key(e) for e in new_refs)
  operation, equivalence, moved, pairings, selected = _classify_bindings(
    before, after, ns, reference_changed, complete)
  counts_before, counts_after = len(before) if before_complete else VOID, len(after) if after_complete else VOID
  signed = counts_after - counts_before if complete else VOID
  if complete and additions != VOID and removals != VOID:
    added, removed = additions[identifier], removals[identifier]
  else:
    added = removed = VOID
  if parent == ABSENT and complete:
    # Initial creation is a known complete state, not a missing parent blob.
    added, removed = len(after), 0
  changes = _complete_changes(before, after) if complete and semantic_complete else VOID
  parent_evidence = []
  inherited, novel_creation, merge_conflict = False, False, False
  new_merge_creations = ABSENT
  if len(merge_parents) > 1:
    for merge_parent in merge_parents:
      state = states.get((merge_parent, ns["namespace"]))
      bindings = state["assignments"].get(identifier, []) if state else []
      parent_evidence.append({"parent_commit": merge_parent,
        "bindings": bindings if state and state["identifiers_complete"] else VOID,
        "coverage_status": "COMPLETE" if state and state["identifiers_complete"] else "UNAVAILABLE"})
    all_parent_complete = all(p["coverage_status"] == "COMPLETE" for p in parent_evidence)
    if all_parent_complete and after_complete:
      union_keys = set(_binding_key(b) for p in parent_evidence for b in p["bindings"])
      # Multiplicity capacity is the maximum demonstrable parent multiplicity,
      # not the sum (two inherited copies of one ancestral binding are not two origins).
      inherited_capacity = Counter()
      for p in parent_evidence:
        count = Counter(_binding_key(b) for b in p["bindings"])
        for key, number in count.items():
          inherited_capacity[key] = max(inherited_capacity[key], number)
      child_count = Counter(_binding_key(b) for b in after)
      new_merge_creations = sum(max(0, number - inherited_capacity[key]) for key, number in child_count.items())
      inherited = bool(after) and all(key in union_keys and number <= inherited_capacity[key]
                                     for key, number in child_count.items())
      novel_creation = new_merge_creations > 0
      parent_semantics = {b["semantic_reference"]["canonical"] for p in parent_evidence for b in p["bindings"]}
      result_semantics = {b["semantic_reference"]["canonical"] for b in after}
      merge_conflict = len(parent_semantics) > 1 and len(result_semantics) > 1
    else:
      new_merge_creations = VOID
  request = {"repository": repository, "namespace": ns["namespace"], "identifier": identifier,
    "previous": _scoped_bindings(before, before_complete), "new": _scoped_bindings(after, after_complete),
    "operation": operation, "revision": revision, "authorization_references": copy.deepcopy(carried)}
  auth_reference, auth_status, auth_evidence = _verify_authorization(provider, request, carried)
  authorization = ns.get("authorization")
  requirement = authorization.get(operation, VOID) if isinstance(authorization, dict) else VOID
  unresolved = []
  disposition, assessed = "PASS", "ASSESSED"
  if not semantic_complete:
    disposition, assessed = "HOLD", "NOT_ASSESSED"
    unresolved.append("required semantic extraction unavailable")
  if operation in (VOID, "AMBIGUOUS_TRANSITION", "DUPLICATE"):
    disposition = "HOLD"
    unresolved.append("required structural evidence unavailable" if operation == VOID else operation)
    if operation == VOID:
      assessed = "NOT_ASSESSED"
  if not history["complete"]:
    disposition, assessed = "HOLD", "NOT_ASSESSED"
    unresolved.append("original history unavailable; earliest observed is not proof of origin")
  if len(history["origin_evidence"]) > 1:
    disposition, assessed = "HOLD", "NOT_ASSESSED"
    unresolved.append("multiple incomparable demonstrated origins; precedence resolution VOID")
  if not _declared(ns.get("history")):
    disposition, assessed = "HOLD", "NOT_ASSESSED"
    unresolved.append("historical retention requirement VOID")
  if ns["_regex"].get("identifier_pattern") is None:
    disposition, assessed = "HOLD", "NOT_ASSESSED"
    unresolved.append("identifier validation pattern VOID")
  cardinality = ns.get("cardinality", VOID)
  if not isinstance(cardinality, dict) or not all(isinstance(cardinality.get(k), int) and
      not isinstance(cardinality.get(k), bool) for k in ("min", "max")):
    disposition, assessed = "HOLD", "NOT_ASSESSED"
    unresolved.append("permitted cardinality VOID")
  elif after_complete and after and len(after) < cardinality["min"]:
    disposition = "HOLD"
    unresolved.append("declared minimum cardinality violated")
  if auth_status in ("INVALID_SCOPE", "EXPLICITLY_DENIED"):
    disposition = "HOLD"
    unresolved.append("authorization " + auth_status)
  if auth_reference != ABSENT and auth_status == VOID:
    disposition = "HOLD"
    unresolved.append("referenced authorization dependency unavailable or unverifiable; absence is not denial")
  inherited_creation = len(merge_parents) > 1 and inherited and operation == "CREATE" and new_merge_creations == 0
  if not inherited_creation:
    if requirement == "REQUIRED" and auth_status != "VERIFIED":
      disposition = "HOLD"
      unresolved.append("required authorization is " + auth_status)
    elif requirement not in ("REQUIRED", "NOT_REQUIRED", "PERMITTED_WITHOUT_AUTHORIZATION"):
      disposition = "HOLD"
      unresolved.append("authorization policy for operation VOID")
  else:
    # Historical origin transition remains separately assessed; never invent or
    # transfer its authorization merely because this merge inherited the binding.
    auth_evidence["inherited_creation"] = True
    auth_evidence["authorization_inherited"] = False
  # A retirement and subsequent creation is a new episode and needs new evidence.
  prior_retirements = [r for r in history["retirement_boundaries"] if r != revision]
  if operation == "CREATE" and prior_retirements and not inherited_creation:
    reuse = ns.get("reuse_permission", VOID)
    if reuse != "PERMITTED" and not (reuse == "REQUIRED_AUTHORIZATION" and auth_status == "VERIFIED"):
      disposition = "HOLD"
      unresolved.append("historical reuse permission " + str(reuse))
  if not before_state["references_complete"] or not after_state["references_complete"]:
    disposition, assessed = "HOLD", "NOT_ASSESSED"
    unresolved.append("reference evidence incomplete")
  authorization_coverage = ("COMPLETE" if auth_status in ("VERIFIED", "INVALID_SCOPE", "EXPLICITLY_DENIED") else
    "UNAVAILABLE" if auth_evidence.get("acquisition_status") != "AVAILABLE" else "UNVERIFIABLE")
  coverage = {"before": "COMPLETE" if before_complete else "UNAVAILABLE",
    "after": "COMPLETE" if after_complete else "UNAVAILABLE",
    "semantics": "COMPLETE" if semantic_complete and complete else "UNAVAILABLE",
    "history": "COMPLETE" if history["complete"] else "PARTIAL", "authorization": authorization_coverage,
    "references": "COMPLETE" if before_state["references_complete"] and after_state["references_complete"] else "UNAVAILABLE",
    "before_acquisition_errors": before_state["errors"], "after_acquisition_errors": after_state["errors"]}
  locations = lambda bindings, available: ([b["location"] for b in bindings] if bindings else ABSENT) if available else VOID
  semantics = lambda bindings, available, sem_ok: (
    [b["semantic_reference"]["raw"] for b in bindings] if bindings else ABSENT) if available and sem_ok else VOID
  anchors = [b["location"] for b in before + after]
  anchors += [e["location"] for e in previous_refs + new_refs]
  origin_evidence = copy.deepcopy(history["origin_evidence"])
  # Claims remain assertions with raw full anchors, not independently approved
  # precedence. No statement date or Git timestamp is a winning rule.
  claims = []
  for origin in origin_evidence or history["earliest_observed_evidence"]:
    for binding in origin["bindings"]:
      claims.append({"kind": "demonstrable assignment", "location": binding["location"],
                     "semantic_reference": binding["semantic_reference"], "raw": binding["raw_record"],
                     "origin_status": "DEMONSTRATED" if history["complete"] else "OBSERVED_ONLY"})
  claims += copy.deepcopy(new_refs)
  boundary = copy.deepcopy(history_boundary)
  boundary["coverage"] = coverage["history"]
  record = AssignmentTransition(
    record_schema_version="1", repository=repository, namespace=ns["namespace"], identifier=identifier,
    assignment_declaration_reference=declaration_reference, declaration_digest=digest,
    declaration_version=declaration["version"], parent_commit=parent, transition_commit=revision,
    original_assignment_commit=history["original_assignment_commit"],
    previous_assignment_location=locations(before, before_complete),
    new_assignment_location=locations(after, after_complete),
    previous_semantic_reference=semantics(before, before_complete, before_state["semantics_complete"]),
    new_semantic_reference=semantics(after, after_complete, after_state["semantics_complete"]),
    counts_before=counts_before, counts_after=counts_after, added_occurrences=added, removed_occurrences=removed,
    signed_difference=signed, permitted_cardinality=cardinality, operation=operation,
    operation_status="NOT_ASSESSED" if operation == VOID else "ASSESSED",
    authorization_reference=auth_reference, authorization_status=auth_status, coverage_status=coverage,
    history_boundary=boundary, evidence_references=anchors + [declaration_reference],
    acquisition_method="LOCAL_GIT_COMPLETE_BLOBS_AND_PARENT_CHILD_DAG", gate_disposition=disposition,
    assessment_status=assessed, unresolved_fields=unresolved, assessor="agent_preflight.py/WO-M3", observation_date=VOID,
    previous_bindings=before if before_complete else VOID, new_bindings=after if after_complete else VOID,
    semantic_equivalence=equivalence, structural_location_changed=moved,
    occurrence_accounting="RAW_DIFF_ASSIGNMENT_MATCHES", complete_binding_changes=changes,
    raw_diff_evidence=diff, candidate_pairings=pairings, selected_pairing=selected,
    earliest_observed_assignment_commit=history["earliest_observed_assignment_commit"],
    current_episode_origin=history["current_episode_origin"],
    original_assignment_commit_scope="IDENTIFIER_LIFETIME_WITHIN_DECLARED_NAMESPACE",
    origin_evidence=origin_evidence, episodes=history["episodes"], retirement_boundaries=history["retirement_boundaries"],
    authorization_request=request, authorization_evidence=auth_evidence, authorization_requirement=requirement,
    merge_parents=merge_parents if len(merge_parents) > 1 else [], inherited=inherited,
    novel_merge_creation=novel_creation, new_merge_result_creations=new_merge_creations,
    merge_parent_evidence=parent_evidence, merge_conflict_detected=merge_conflict, winning_parent=VOID,
    claims=claims, precedence_resolution=VOID,
    exclusion_evidence=_unique_evidence(before_state["exclusions"] + after_state["exclusions"]))
  return record.to_dict()


def audit_assignments(repo, base, head="HEAD", declaration_path=None, repository=None,
                      authorization_provider=None, evidence_overrides=None, rename_threshold=None):
  """Audit explicitly declared assignments using pinned local Git evidence only.

  The caller is responsible for choosing a trusted base and independently
  provisioning any verifier. No repository code, environment approval, or
  declaration-specified callback is executed. Fault overrides only remove access.
  """
  acquisition = _AssignmentGit(repo, evidence_overrides)
  base_sha, head_sha = acquisition.resolve(base), acquisition.resolve(head)
  repository = repository if repository is not None else os.path.realpath(os.fspath(repo))
  if not isinstance(repository, str) or not repository:
    raise ValueError("repository must be an explicit identity string")
  if rename_threshold is not None:
    if isinstance(rename_threshold, str) and rename_threshold.endswith("%"):
      rename_threshold = rename_threshold[:-1]
    if isinstance(rename_threshold, bool) or not re.fullmatch(r"\d{1,3}", str(rename_threshold)):
      raise ValueError("rename_threshold must be None or 0..100")
    rename_threshold = int(rename_threshold)
    if not 0 <= rename_threshold <= 100:
      raise ValueError("rename_threshold must be None or 0..100")
  merge_bases_raw = acquisition.text("merge-base", "--all", base_sha, head_sha, optional=True)
  merge_bases = merge_bases_raw.splitlines() if merge_bases_raw else []
  result = {"record_schema_version": "1", "repository": repository,
    "base_commit": base_sha, "head_commit": head_sha,
    "merge_base": merge_bases[0] if len(merge_bases) == 1 else merge_bases if merge_bases else VOID,
    "records": [], "declaration_migrations": [], "boundaries": [], "history": [],
    "coverage_status": {"assignment_assessment": "NOT_CONFIGURED", "history": "NOT_CONFIGURED"},
    "configuration_status": "NOT_CONFIGURED", "gate_disposition": VOID,
    "assessment_status": "NOT_CONFIGURED", "merge_blocking_policy": VOID,
    "unresolved_fields": [], "section_15_policy_defaults": VOID}
  if declaration_path is None:
    result["unresolved_fields"].append("explicit assignment declaration path not configured")
    return result
  declaration_path = os.fspath(declaration_path)
  if (not declaration_path or declaration_path.startswith("/") or ".." in declaration_path.split("/") or
      "\0" in declaration_path):
    raise ValueError("declaration_path must be a repository-relative path")
  trusted_raw = acquisition.blob(base_sha, declaration_path)
  if trusted_raw == ABSENT:
    result["unresolved_fields"].append("declaration absent at pinned trusted base")
    return result
  if trusted_raw == VOID:
    result.update(configuration_status="UNAVAILABLE", gate_disposition="HOLD", assessment_status="NOT_ASSESSED")
    result["coverage_status"] = {"declaration": "UNAVAILABLE", "assignment_assessment": "UNAVAILABLE"}
    result["boundaries"].append({"revision": base_sha, "path": declaration_path, "reason": "trusted declaration unavailable"})
    return result
  digest = hashlib.sha256(trusted_raw).hexdigest()
  declaration_reference = _anchor(repository, base_sha, declaration_path,
    acquisition.tree(base_sha)[declaration_path][2], VOID,
    [1, max(1, len(trusted_raw.splitlines()))])
  result.update(assignment_declaration_reference=declaration_reference, declaration_digest=digest)
  try:
    declaration, namespaces = _compile_declaration(trusted_raw)
  except (ValueError, TypeError, KeyError, re.error, UnicodeError) as error:
    result.update(configuration_status="MALFORMED", gate_disposition="HOLD", assessment_status="NOT_ASSESSED")
    result["coverage_status"] = {"declaration": "MALFORMED", "assignment_assessment": "UNAVAILABLE"}
    result["unresolved_fields"].append("malformed declaration: " + str(error))
    return result
  result["declaration_version"] = declaration["version"]
  ref_snapshot = (acquisition.text("for-each-ref", "--format=%(objectname) %(refname)", optional=True) or "").splitlines()
  local_tips = []
  for item in ref_snapshot:
    oid = item.split(" ", 1)[0]
    commit = acquisition.text("rev-parse", "--verify", "--end-of-options", oid + "^{commit}", optional=True)
    if commit:
      local_tips.append(commit.strip())
  order_raw = acquisition.text("rev-list", "--reverse", "--topo-order", head_sha, base_sha,
                               *sorted(set(local_tips)), optional=True)
  order = order_raw.splitlines() if order_raw else []
  candidate_raw = acquisition.text("rev-list", "--reverse", "--topo-order", head_sha, "--not", base_sha, optional=True)
  candidates = candidate_raw.splitlines() if candidate_raw else []
  candidate_set, parents = set(candidates), {}
  graph_complete = order_raw is not None and candidate_raw is not None
  if not graph_complete:
    result["boundaries"].append({"reason": "history traversal unavailable", "base": base_sha, "head": head_sha})
  for revision in order:
    raw = acquisition.text("cat-file", "-p", revision, optional=True)
    if raw is None:
      parents[revision] = []
      graph_complete = False
      result["boundaries"].append({"revision": revision, "reason": "commit unavailable"})
    else:
      header = raw.split("\n\n", 1)[0]
      parents[revision] = [line[7:] for line in header.splitlines() if line.startswith("parent ")]
      for parent in parents[revision]:
        if parent not in order:
          graph_complete = False
          result["boundaries"].append({"revision": revision, "unavailable_parent": parent,
                                        "reason": "shallow or unavailable ancestor"})
  # Grafts/replacements are detectable local rewrite mechanisms; no replacement
  # content is accepted as recovered provenance.
  replacements = acquisition.text("for-each-ref", "--format=%(refname)", "refs/replace", optional=True) or ""
  graft_path = acquisition.text("rev-parse", "--git-path", "info/grafts", optional=True)
  graft_path = graft_path.strip() if graft_path else ""
  if graft_path and not os.path.isabs(graft_path):
    graft_path = os.path.join(os.fspath(repo), graft_path)
  if replacements or (graft_path and os.path.exists(graft_path)):
    graph_complete = False
    result["boundaries"].append({"reason": "local replacement/graft history cannot prove original origin",
                                  "replace_refs": replacements.splitlines()})
  if acquisition.overrides.get("history_incomplete"):
    graph_complete = False
    result["boundaries"].append({"reason": acquisition.overrides.get("reason", "operator reports incomplete/rewritten history"),
                                  "source": "removal-only evidence override"})
  result["revision_graph"] = [{"revision": revision, "parents": parents[revision],
                                "candidate": revision in candidate_set} for revision in order]
  result["local_ref_snapshot"] = ref_snapshot
  result["history_boundary"] = {"scope": "ALL_AVAILABLE", "roots": [r for r in order if not parents[r]],
                                "boundaries": copy.deepcopy(result["boundaries"]),
                                "graph_coverage": "COMPLETE" if graph_complete else "PARTIAL"}
  # Declaration migrations are assessed using the original pinned declaration,
  # including a transient mutation subsequently restored at the candidate tip.
  for revision in candidates:
    for parent in parents.get(revision, []) or [ABSENT]:
      old = acquisition.blob(parent, declaration_path) if parent != ABSENT else ABSENT
      new = acquisition.blob(revision, declaration_path)
      if old != new:
        migration = {"parent_commit": parent, "transition_commit": revision,
          "path": declaration_path, "trusted_declaration_reference": declaration_reference,
          "trusted_declaration_digest": digest,
          "previous_digest": hashlib.sha256(old).hexdigest() if isinstance(old, bytes) else old,
          "candidate_digest": hashlib.sha256(new).hexdigest() if isinstance(new, bytes) else new,
          "previous_raw": old.decode("utf-8", "replace") if isinstance(old, bytes) else old,
          "candidate_raw": new.decode("utf-8", "replace") if isinstance(new, bytes) else new,
          "previous_location": _anchor(repository, parent, declaration_path,
            (acquisition.tree(parent) or {}).get(declaration_path, (None, None, VOID))[2], VOID,
            [1, max(1, len(old.splitlines()))]) if isinstance(old, bytes) else old,
          "candidate_location": _anchor(repository, revision, declaration_path,
            (acquisition.tree(revision) or {}).get(declaration_path, (None, None, VOID))[2], VOID,
            [1, max(1, len(new.splitlines()))]) if isinstance(new, bytes) else new,
          "authorization_status": VOID, "gate_disposition": "HOLD",
          "assessment_status": "NOT_ASSESSED", "candidate_adopted": False,
          "reason": "declaration migration requires separate review; pinned base rules remain operative"}
        result["declaration_migrations"].append(migration)
  blob_revisions = order + [base_sha, head_sha] + [p for values in parents.values() for p in values]
  blob_acquisition = _acquire_assignment_blobs(acquisition, blob_revisions, namespaces, declaration_path)
  result["blob_acquisition"] = blob_acquisition
  result["boundaries"].extend(blob_acquisition["unavailable"])
  states, identifiers_by_namespace, history_maps = {}, {}, {}
  configured, unconfigured = [], []
  for ns in namespaces:
    name = ns["namespace"]
    if ns["_regex"].get("assignment_pattern") is None or not _declared(ns.get("id_group")):
      unconfigured.append(name)
      for revision in candidates:
        for parent in parents.get(revision, []) or [ABSENT]:
          record = _unknown_transition(repository, name, parent, revision, declaration_reference, digest,
                                       "assignment pattern or id_group absent")
          record["declaration_version"] = declaration["version"]
          record["coverage_status"]["blobs"] = blob_acquisition["status"]
          result["records"].append(record)
      continue
    configured.append(name)
    identifiers = set()
    for revision in order:
      state = _parse_assignment_state(acquisition, revision, ns, repository, declaration_path, namespaces)
      states[(revision, name)] = state
      identifiers.update(state["assignments"])
      identifiers.update(state["references"])
      for missing in state["unavailable_files"]:
        result["boundaries"].append(dict(missing, namespace=name))
    identifiers_by_namespace[name] = sorted(identifiers)
    for identifier in sorted(identifiers):
      history_maps[(name, identifier)] = _history_for_identifier(order, parents, states, name,
                                                               identifier, graph_complete)
  result["history_boundary"]["boundaries"] = _unique_evidence(result["boundaries"])
  empty_state = {"assignments": {}, "references": {}, "exclusions": [], "files": [],
                 "unavailable_files": [], "errors": [], "identifiers_complete": True,
                 "semantics_complete": True, "references_complete": True}
  namespace_lookup = {ns["namespace"]: ns for ns in namespaces}
  carried_cache = {}
  for revision in candidates:
    merge_parents = parents.get(revision, [])
    carried_cache[revision] = _git_authorization_references(acquisition, revision, repository)
    for parent in merge_parents or [ABSENT]:
      for name in configured:
        ns = namespace_lookup[name]
        after_state = states[(revision, name)]
        before_state = states.get((parent, name), empty_state if parent == ABSENT else None)
        if before_state is None:
          before_state = dict(empty_state, identifiers_complete=False, semantics_complete=False,
                              references_complete=False)
        if parent != ABSENT:
          diff, additions, removals = _acquire_diff(acquisition, parent, revision, ns,
                                                   before_state, after_state, rename_threshold)
        else:
          diff, additions, removals = {"parent": ABSENT, "revision": revision, "patch": VOID}, VOID, VOID
        for identifier in identifiers_by_namespace[name]:
          record = _build_assignment_transition(acquisition, repository, declaration, declaration_reference,
            digest, ns, identifier, parent, revision, merge_parents, before_state, after_state, states,
            history_maps[(name, identifier)][revision], result["history_boundary"], diff,
            additions, removals, authorization_provider, carried_cache[revision])
          result["records"].append(record)
  for (name, identifier), histories in sorted(history_maps.items()):
    if head_sha in histories:
      result["history"].append(dict(namespace=name, identifier=identifier, **histories[head_sha]))
  result["historical_origins"] = _unique_evidence([dict(origin, scope="ANCESTRY_SPECIFIC_DECLARED_NAMESPACE")
    for histories in history_maps.values() for history in histories.values() for origin in history["origin_evidence"]])
  # Empty or inaccessible scopes are observable even when no identifier could be extracted.
  namespace_coverage = {}
  for name in configured:
    ns_states = [states[(r, name)] for r in order]
    namespace_coverage[name] = {
      "identifiers": "COMPLETE" if all(s["identifiers_complete"] for s in ns_states) else "UNAVAILABLE",
      "semantics": "COMPLETE" if all(s["semantics_complete"] for s in ns_states) else "UNAVAILABLE",
      "references": "COMPLETE" if all(s["references_complete"] for s in ns_states) else "UNAVAILABLE",
      "history": "COMPLETE" if graph_complete and all(s["identifiers_complete"] for s in ns_states) else "PARTIAL"}
  result["coverage_status"] = {"declaration": "COMPLETE", "namespaces": namespace_coverage,
    "blobs": blob_acquisition["status"],
    "history": "COMPLETE" if graph_complete and all(v["history"] == "COMPLETE" for v in namespace_coverage.values()) else "PARTIAL",
    "assignment_assessment": "COMPLETE" if not unconfigured else "NOT_CONFIGURED"}
  result["unconfigured_namespaces"] = unconfigured
  result["configuration_status"] = "CONFIGURED" if not unconfigured else "PARTIAL" if configured else "NOT_CONFIGURED"
  findings_hold = bool(result["declaration_migrations"]) or any(r["gate_disposition"] == "HOLD" for r in result["records"])
  missing = not graph_complete or any(v["identifiers"] != "COMPLETE" or v["semantics"] != "COMPLETE" or v["references"] != "COMPLETE"
                                     for v in namespace_coverage.values())
  result["gate_disposition"] = "HOLD" if findings_hold or (configured and missing) else VOID if unconfigured else "PASS"
  result["assessment_status"] = ("NOT_ASSESSED" if missing or any(r["assessment_status"] == "NOT_ASSESSED" for r in result["records"])
                                  else "NOT_CONFIGURED" if unconfigured else "ASSESSED")
  if unconfigured:
    result["unresolved_fields"].append("assignment acquisition not configured for: " + ", ".join(unconfigured))
  if result["declaration_migrations"]:
    result["unresolved_fields"].append("candidate declaration migration held separately")
  result["boundaries"] = _unique_evidence(result["boundaries"])
  return result


def _write_assignment_report(path, report):
  # This side effect exists only behind an explicit caller/CLI output path.
  with open(os.fspath(path), "w", encoding="utf-8") as output:
    json.dump(report, output, indent=2, sort_keys=True, ensure_ascii=True)
    output.write("\n")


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
    ok = [c1, c2, c3, c4, c5, c6, c7, c8, c9, c10, c11, c12, c13, c14, c15, c16]
    print(f"selftest: {len(ok)} checks, {ok.count(False)} failed")
    return 0 if all(ok) else 1


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    p = argparse.ArgumentParser()
    p.add_argument("repo"); p.add_argument("--base", default="main"); p.add_argument("--remote", default="origin")
    p.add_argument("--id-regex"); p.add_argument("--id-assign-regex"); p.add_argument("--no-fetch", action="store_true")
    p.add_argument("--branch", help="branch name when HEAD is detached (CI)")
    p.add_argument("--assignment-declaration", help="explicit repository-relative declaration path, read only from pinned base")
    p.add_argument("--assignment-report", help="explicit JSON report output path; no verifier is invented by the CLI")
    p.add_argument("--assignment-head", default="HEAD", help="candidate ref for the assignment evidence channel only")
    a = p.parse_args()
    try:
        holds, notes = check(a.repo, a.base, a.remote, a.id_regex or None, not a.no_fetch, a.branch,
                             a.id_assign_regex or None, assignment_declaration=a.assignment_declaration,
                             assignment_report=a.assignment_report, assignment_head=a.assignment_head)
    except (RuntimeError, ValueError, OSError) as e:
        print("ERROR", e); sys.exit(2)
    print("HOLD" if holds else "PASS")
    for x in holds + notes:
        print(" -", x)
    print(" - G2 CI, G6 repo rules, G7 destructive ops, G8 user decisions: checked by the agent, not here")
    sys.exit(1 if holds else 0)

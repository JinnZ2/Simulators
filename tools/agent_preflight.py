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
import argparse, os, re, shutil, subprocess, sys, tempfile
from collections import Counter

from datetime import datetime, timezone
import fnmatch, hashlib, itertools, json, unicodedata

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



# WO-M3 interface v1: see assignment-contract.md. No repository policy is inferred
# from prose, filenames, authorship or trailers. All declaration trust is BASE-pinned.
# Byte acquisition deliberately does not use git(), which strips semantic whitespace.
ASSIGNMENT_SCHEMA = "1.0"
_FULL_SHA = re.compile(r"^(?:[0-9a-f]{40}|[0-9a-f]{64})$")
_FLAGS = {k: getattr(re, k) for k in ("MULTILINE", "DOTALL", "IGNORECASE", "VERBOSE", "ASCII")}


class _AcquisitionError(RuntimeError):
    pass


def _canonical(value):
    return unicodedata.normalize("NFC", value).strip()


def _digest(value):
    return hashlib.sha256(value).hexdigest()


def _json_text(raw):
    # Duplicate keys and nonfinite numbers are invalid evidence, not last-key wins.
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise ValueError("duplicate JSON key: " + key)
            result[key] = value
        return result
    def invalid(value):
        raise ValueError("nonfinite JSON value: " + value)
    return json.loads(raw, object_pairs_hook=pairs, parse_constant=invalid)


def _field(obj, rule):
    if not isinstance(rule, str):
        raise ValueError("field rule must be a string")
    if not rule.startswith("/"):
        return obj[rule] if rule else obj
    for token in rule[1:].split("/"):
        token = token.replace("~1", "/").replace("~0", "~")
        obj = obj[int(token)] if isinstance(obj, list) else obj[token]
    return obj


def _scoped(path, rule):
    def matches(pattern):
        return path.startswith(pattern) if pattern.endswith("/") else fnmatch.fnmatchcase(path, pattern)
    return any(matches(p) for p in rule["paths"]) and not any(matches(p) for p in rule["exclusions"])


def _binding(occurrence):
    semantic = occurrence["semantic"]
    return (occurrence["location"]["path"], occurrence["location"]["structural_locator"],
            semantic["sha256"] if isinstance(semantic, dict) else "VOID")


def _scope_bindings(occurrences):
    if not occurrences:
        return "ABSENT"
    return [{"path": path, "structural_locator": locator, "statement_sha256": digest}
            for path, locator, digest in sorted(_binding(o) for o in occurrences)]


def _empty_record(namespace="VOID", identifier="VOID", parent="VOID", child="VOID"):
    return dict(namespace=namespace, identifier=identifier, parent_commit=parent,
                transition_commit=child, previous_assignment_location="VOID",
                new_assignment_location="VOID", previous_semantic_reference="VOID",
                new_semantic_reference="VOID", counts_before="VOID", counts_after="VOID",
                added_occurrences="VOID", removed_occurrences="VOID", signed_difference="VOID",
                permitted_cardinality=1, operation="VOID", authorization_reference="VOID",
                authorization_status="VOID", original_assignment_commit="VOID",
                earliest_observed_assignment_commit="VOID", first_identifier_assignment_commit="VOID",
                history_boundary="VOID", coverage_status="PARTIAL", assessment_status="NOT_ASSESSED",
                gate_disposition="HOLD", findings=[], candidate_pairings=[], evidence_references=[],
                unresolved_fields=[], precedence_claims=[], invalid_scope_fields=[])


def _near_duplicate(left, right):
    """Suspicion only: never use this result as an identifier equality relation."""
    if left == right:
        return None
    if left.casefold() == right.casefold():
        return "case"
    unpad = lambda x: re.sub(r"[0-9]+", lambda m: str(int(m.group())), x)
    if unpad(left.casefold()) == unpad(right.casefold()):
        return "zero-padding"
    a, b = re.search(r"([0-9]+)$", left), re.search(r"([0-9]+)$", right)
    if a and b and int(a.group()) == int(b.group()) and left[:a.start()] != right[:b.start()]:
        return "prefix"
    return None


class _AssignmentAssessor:
    """Read-only complete-state/DAG assessor. Structural and authority channels stay separate."""
    def __init__(self, repo, base, head, declaration_path, repository, rename_threshold):
        self.repo, self.base_arg, self.head_arg = os.fspath(repo), base, head
        self.path, self.repository_arg = declaration_path, repository
        self.trees, self.blobs, self.states, self.parents = {}, {}, {}, {}
        self.lineages, self.seen, self.episodes, self.first, self.claims = {}, {}, {}, {}, []
        self.claim_keys = set()
        self.unavailable_commits = set()
        self.approval_records, self.authority_cache, self.ancestor_cache = [], {}, {}
        self.result = dict(record_schema_version=ASSIGNMENT_SCHEMA,
                           repository=repository or os.path.basename(os.path.abspath(self.repo)),
                           base_tip="VOID", head="VOID", merge_base="VOID",
                           configuration_status="NOT_CONFIGURED", coverage_status="NOT_CONFIGURED",
                           assessment_status="NOT_ASSESSED", gate_disposition="NOT_CONFIGURED",
                           blocking=False, declarations=[], declaration_migration=dict(detected=False,
                           separate_review_required=False, gate_disposition="NOT_APPLICABLE", changes=[]),
                           records=[], history=dict(boundary="VOID", identifiers=[], claims=[]),
                           unresolved_fields=[], findings=[], assessor="agent_preflight.py/WO-M3-v1",
                           observation_date=datetime.now(timezone.utc).isoformat(),
                           acquisition_method="local Git complete trees/blobs and parent-child DAG",
                           rename_threshold=rename_threshold)
        self.history_boundary = "COMPLETE"

    def run_git(self, *args):
        # Even a partial clone must not lazily fetch an unavailable object.
        env = dict(os.environ, GIT_NO_LAZY_FETCH="1", GIT_NO_REPLACE_OBJECTS="1")
        r = subprocess.run(["git", "-c", "protocol.allow=never", "-C", self.repo, *args], capture_output=True, env=env)
        if r.returncode:
            raise _AcquisitionError("git %s: %s" % (" ".join(args), r.stderr.decode("utf-8", "replace").strip()))
        return r.stdout

    def resolve(self, revision):
        return self.run_git("rev-parse", "--verify", "--end-of-options", revision + "^{commit}").decode().strip()

    def tree(self, commit):
        if commit == "ABSENT":
            return {}
        if commit not in self.trees:
            entries = {}
            for entry in self.run_git("ls-tree", "-rz", "--full-tree", commit).split(b"\0"):
                if entry:
                    header, path = entry.split(b"\t", 1)
                    mode, kind, blob = header.decode("ascii").split()
                    entries[path.decode("utf-8", "surrogateescape")] = (mode, kind, blob)
            self.trees[commit] = entries
        return self.trees[commit]

    def blob(self, commit, path):
        entry = self.tree(commit).get(path)
        if not entry:
            return None
        mode, kind, sha = entry
        if kind != "blob" or mode not in ("100644", "100755"):
            raise _AcquisitionError("required path is not a regular blob: " + path)
        if sha not in self.blobs:
            self.blobs[sha] = self.run_git("cat-file", "blob", sha)
        return sha, self.blobs[sha]

    def evidence(self, commit, path, blob, lines=None, locator=None, rule=None):
        return dict(repository=self.result["repository"], revision=commit, path=path, blob_sha=blob,
                    line_range=lines, structural_locator=locator, extraction_rule=rule)

    def ancestry(self, older, newer):
        key = (older, newer)
        if key not in self.ancestor_cache:
            r = subprocess.run(["git", "-c", "protocol.allow=never", "-C", self.repo,
                                "merge-base", "--is-ancestor", older, newer], capture_output=True,
                               env=dict(os.environ, GIT_NO_LAZY_FETCH="1", GIT_NO_REPLACE_OBJECTS="1"))
            if r.returncode not in (0, 1):
                raise _AcquisitionError(r.stderr.decode("utf-8", "replace").strip())
            self.ancestor_cache[key] = r.returncode == 0
        return self.ancestor_cache[key]

    @staticmethod
    def validate_scope(rule):
        if not isinstance(rule, dict):
            raise ValueError("scope must be an object")
        for key in ("paths", "exclusions"):
            if not isinstance(rule.get(key), list) or any(not isinstance(p, str) or not p or
                    p.startswith("/") or ".." in p.split("/") or "\0" in p for p in rule[key]):
                raise ValueError("explicit relative paths/exclusions required")

    @staticmethod
    def regex(rule):
        flags = 0
        for name in rule.get("flags", []):
            if name not in _FLAGS:
                raise ValueError("unsupported regex flag: " + str(name))
            flags |= _FLAGS[name]
        if not isinstance(rule.get("pattern"), str) or not rule["pattern"]:
            raise ValueError("nonempty extraction pattern required")
        rx = re.compile(rule["pattern"], flags)
        for group in [rule.get("identifier_group", 1)] + ([rule["statement_group"]]
                if rule.get("statement_group") is not None else []) + rule.get("metadata_groups", []) + rule.get("claim_groups", []):
            if isinstance(group, bool) or not ((isinstance(group, int) and 0 <= group <= rx.groups) or
                    (isinstance(group, str) and group in rx.groupindex)):
                raise ValueError("invalid regex capture selector: " + str(group))
        return rx

    def validate(self, declaration):
        if not isinstance(declaration, dict) or type(declaration.get("schema_version")) is not int or declaration["schema_version"] != 1:
            raise ValueError("declaration schema_version must be 1")
        for key in ("version", "repository"):
            if not isinstance(declaration.get(key), str) or not declaration[key].strip():
                raise ValueError("declaration requires " + key)
        if not isinstance(declaration.get("provenance"), dict) or not declaration["provenance"]:
            raise ValueError("declaration provenance required")
        if not isinstance(declaration.get("namespaces"), list):
            raise ValueError("namespaces must be a list")
        if self.repository_arg and self.repository_arg != declaration["repository"]:
            raise ValueError("declared repository differs from requested repository")
        names = set()
        for ns in declaration["namespaces"]:
            if not isinstance(ns, dict) or not isinstance(ns.get("namespace"), str) or not ns["namespace"]:
                raise ValueError("namespace name required")
            if ns["namespace"] in names:
                raise ValueError("duplicate namespace")
            names.add(ns["namespace"])
            self.validate_scope(ns)
            if not isinstance(ns.get("version"), str) or not ns["version"]:
                raise ValueError("namespace version required")
            if ns.get("kind") not in ("IDENTIFIER", "LABEL"):
                raise ValueError("namespace kind must be IDENTIFIER or LABEL")
            if ns.get("normalization") != ["NFC", "trim"]:
                raise ValueError("only NFC and surrounding trim normalization is permitted")
            if not isinstance(ns.get("identifier_pattern"), str) or not ns["identifier_pattern"]:
                raise ValueError("identifier_pattern required")
            re.compile(ns["identifier_pattern"])
            retention = ns.get("historical_retention", {})
            if retention.get("scope") != "all" or retention.get("identifier_reuse") != "forbidden":
                raise ValueError("complete history and forbidden reuse required")
            requirements = ns.get("authorization_requirements", {})
            if not isinstance(requirements, dict) or any(not isinstance(v, bool) for v in requirements.values()):
                raise ValueError("authorization requirements must be explicit booleans")
            if ns["kind"] == "LABEL" and ns.get("assignment"):
                raise ValueError("LABEL namespace cannot declare assignments")
            if ns["kind"] == "IDENTIFIER" and (isinstance(ns.get("permitted_cardinality"), bool) or
                    ns.get("permitted_cardinality") != 1):
                raise ValueError("permitted_cardinality must be exactly 1")
            for key in ("references", "claims"):
                if ns.get(key) is not None:
                    self.validate_scope(ns[key]); self.regex(ns[key])
            if ns["kind"] == "LABEL" and not ns.get("references"):
                raise ValueError("LABEL reference extraction required")
            assignment = ns.get("assignment")
            if not assignment:
                continue
            if not isinstance(assignment, dict):
                raise ValueError("assignment must be an object")
            if assignment.get("adapter") not in ("json", "regex"):
                raise ValueError("assignment adapter must be json or regex")
            if assignment["adapter"] == "regex" and not assignment.get("pattern"):
                continue  # An absent assignment pattern is explicitly NOT_CONFIGURED.
            if assignment["adapter"] == "regex":
                rx = self.regex(assignment)
            else:
                for key in ("records_pointer", "identifier_field"):
                    if not isinstance(assignment.get(key), str):
                        raise ValueError("JSON assignment requires " + key)
                if assignment["records_pointer"] and not assignment["records_pointer"].startswith("/"):
                    raise ValueError("records_pointer must be a JSON Pointer")
                for key in ("metadata_fields", "claim_fields"):
                    if not isinstance(assignment.get(key, []), list) or any(not isinstance(x, str) for x in assignment.get(key, [])):
                        raise ValueError("field selectors must be lists of strings")
                if assignment.get("statement_field") is not None and not isinstance(assignment["statement_field"], str):
                    raise ValueError("statement_field must be a string")
            structural = assignment.get("structural_rule")
            if not isinstance(structural, dict) or len(structural) != 1:
                raise ValueError("one explicit structural_rule required")
            if "identifier_prefix" in structural:
                if not isinstance(structural["identifier_prefix"], str):
                    raise ValueError("structural identifier prefix must be a string")
            elif assignment["adapter"] == "json" and "field" in structural:
                if not isinstance(structural["field"], str):
                    raise ValueError("structural field must be a string")
            elif assignment["adapter"] == "regex" and "group" in structural:
                group = structural["group"]
                if not ((isinstance(group, int) and not isinstance(group, bool) and 0 <= group <= rx.groups) or
                        (isinstance(group, str) and group in rx.groupindex)):
                    raise ValueError("invalid structural capture")
            else:
                raise ValueError("unsupported structural_rule")
        if declaration.get("approvals") is not None:
            self.validate_scope(declaration["approvals"])
        if not isinstance(declaration.get("authorities", []), list):
            raise ValueError("authorities must be a list")
        authorities = set()
        for authority in declaration.get("authorities", []):
            if not isinstance(authority, dict) or not isinstance(authority.get("authority_id"), str) or not authority["authority_id"]:
                raise ValueError("authority_id required")
            if authority["authority_id"] in authorities:
                raise ValueError("duplicate authority_id")
            authorities.add(authority["authority_id"])
            if not authority.get("dependency"):
                self.validate_scope({"paths": [authority.get("path")], "exclusions": []})
                if not isinstance(authority.get("sha256"), str) or not re.fullmatch(r"[0-9a-f]{64}", authority["sha256"]):
                    raise ValueError("authority exact-byte sha256 required")
        history = declaration.get("history", {})
        if not isinstance(history, dict) or not isinstance(history.get("required_commits", []), list) or any(
                not isinstance(s, str) or not _FULL_SHA.fullmatch(s) for s in history.get("required_commits", [])):
            raise ValueError("history required_commits must contain full SHAs")

    @staticmethod
    def configured(ns):
        assignment = ns.get("assignment")
        return ns["kind"] == "LABEL" or bool(assignment and
                (assignment["adapter"] == "json" or assignment.get("pattern")))

    def occurrence(self, ns, rule, record, commit, path, blob, lines, pointer=None):
        regex = rule["adapter"] == "regex"
        get = record.group if regex else lambda selector: _field(record, selector)
        raw_id = get(rule.get("identifier_group", 1) if regex else rule["identifier_field"])
        if not isinstance(raw_id, str) or not _canonical(raw_id):
            raise ValueError("identifier must be a nonempty string")
        identifier = _canonical(raw_id)
        if not re.fullmatch(ns["identifier_pattern"], identifier):
            raise ValueError("identifier does not match declared literal pattern: " + identifier)
        structural = rule["structural_rule"]
        locator = structural["identifier_prefix"] + identifier if "identifier_prefix" in structural else get(
                structural["group"] if regex else structural["field"])
        if not isinstance(locator, str) or not locator:
            raise ValueError("structural locator unavailable")
        statement_rule = rule.get("statement_group" if regex else "statement_field")
        semantic = "VOID"
        if statement_rule is not None:
            try:
                raw = get(statement_rule)
            except (KeyError, IndexError, TypeError):
                raw = None
            if isinstance(raw, str):
                canonical = _canonical(raw)
                semantic = dict(raw=raw, canonical=canonical, sha256=_digest(canonical.encode("utf-8")),
                                extraction_rule=statement_rule, declaration_version=ns["version"])
        metadata, claims = {}, {}
        for selector in rule.get("metadata_groups" if regex else "metadata_fields", []):
            try:
                metadata[str(selector)] = get(selector)
            except (KeyError, IndexError):
                metadata[str(selector)] = {"field_status": "ABSENT"}
        for selector in rule.get("claim_groups" if regex else "claim_fields", []):
            try:
                claims[str(selector)] = get(selector)
            except (KeyError, IndexError):
                pass
        location = self.evidence(commit, path, blob, lines, locator,
                                 dict(adapter=rule["adapter"], structural_rule=structural,
                                      identifier_rule=rule.get("identifier_group", 1) if regex else rule["identifier_field"],
                                      statement_rule=statement_rule, records_pointer=pointer))
        return dict(identifier=identifier, raw_identifier=raw_id, location=location, semantic=semantic,
                    metadata=metadata, claims=claims, raw_record=record.group(0) if regex else record)

    def state(self, commit):
        if commit in self.states:
            return self.states[commit]
        result = {}
        try:
            tree = self.tree(commit)
            tree_error = None
        except _AcquisitionError as exc:
            tree, tree_error = {}, str(exc)
        for ns in self.declaration["namespaces"]:
            name = ns["namespace"]
            state = dict(assignments={}, references={}, claims=[], errors=[], complete=True, semantic_complete=True)
            result[name] = state
            if tree_error:
                state["complete"] = state["semantic_complete"] = False
                state["errors"].append(dict(code="TREE_UNAVAILABLE", revision=commit, detail=tree_error))
                continue
            rule = ns.get("assignment") if ns["kind"] != "LABEL" and self.configured(ns) else None
            if rule and rule.get("statement_group" if rule["adapter"] == "regex" else "statement_field") is None:
                state["semantic_complete"] = False
                state["errors"].append(dict(code="SEMANTIC_EXTRACTION_UNDECLARED", revision=commit))
            for path in sorted(tree):
                assignment_scope = bool(rule and _scoped(path, ns))
                ref_scope = bool(ns.get("references") and _scoped(path, ns["references"]))
                claim_scope = bool(ns.get("claims") and _scoped(path, ns["claims"]))
                if not (assignment_scope or ref_scope or claim_scope):
                    continue
                try:
                    blob, raw = self.blob(commit, path)
                    text = raw.decode("utf-8")
                    occurrences = []
                    if assignment_scope:
                        if rule["adapter"] == "regex":
                            for match in self.regex(rule).finditer(text):
                                lines = [text.count("\n", 0, match.start()) + 1,
                                         text.count("\n", 0, max(match.start(), match.end() - 1)) + 1]
                                occurrences.append(self.occurrence(ns, rule, match, commit, path, blob, lines))
                        else:
                            selected = _field(_json_text(text), rule["records_pointer"])
                            records = selected if isinstance(selected, list) else [selected]
                            for index, record in enumerate(records):
                                if not isinstance(record, dict):
                                    raise ValueError("JSON record must be an object")
                                pointer = rule["records_pointer"] + ("/" + str(index) if isinstance(selected, list) else "")
                                occurrences.append(self.occurrence(ns, rule, record, commit, path, blob,
                                                                  [1, text.count("\n") + 1], pointer))
                        for occurrence in occurrences:
                            state["assignments"].setdefault(occurrence["identifier"], []).append(occurrence)
                            if occurrence["semantic"] == "VOID":
                                state["semantic_complete"] = False
                                state["errors"].append(dict(code="SEMANTIC_FIELD_UNAVAILABLE", revision=commit,
                                                             path=path, identifier=occurrence["identifier"]))
                            if occurrence["claims"]:
                                state["claims"].append(dict(namespace=name, identifier=occurrence["identifier"],
                                                            raw=occurrence["claims"], provenance=occurrence["location"]))
                    for key, active in (("references", ref_scope), ("claims", claim_scope)):
                        if not active:
                            continue
                        extraction = ns[key]
                        for match in self.regex(extraction).finditer(text):
                            raw_id = match.group(extraction.get("identifier_group", 1))
                            if not isinstance(raw_id, str) or not _canonical(raw_id):
                                raise ValueError("reference identifier extraction unavailable")
                            identifier = _canonical(raw_id)
                            evidence = self.evidence(commit, path, blob,
                                [text.count("\n", 0, match.start()) + 1,
                                 text.count("\n", 0, max(match.start(), match.end() - 1)) + 1],
                                rule=dict(pattern=extraction["pattern"], identifier_group=extraction.get("identifier_group", 1)))
                            item = dict(identifier=identifier, raw=match.group(0), evidence=evidence)
                            if key == "references":
                                state["references"].setdefault(identifier, []).append(item)
                            else:
                                state["claims"].append(dict(namespace=name, identifier=identifier,
                                    raw={str(g): match.group(g) for g in extraction.get("claim_groups", [])},
                                    provenance=evidence))
                except (_AcquisitionError, ValueError, TypeError, KeyError, IndexError, UnicodeError) as exc:
                    state["complete"] = False
                    state["errors"].append(dict(code="REQUIRED_STATE_UNAVAILABLE", revision=commit, path=path, detail=str(exc)))
            for values in state["assignments"].values():
                values.sort(key=_binding)
        self.states[commit] = result
        return result

    def reconstruct_history(self, commits):
        """Episode lineage follows actual parents; a merge inherits, never sums, origins."""
        for commit in commits:
            states = self.state(commit)
            node_lineages, node_seen = {}, {}
            for ns in self.declaration["namespaces"]:
                name, state = ns["namespace"], states[ns["namespace"]]
                parent_seen = set().union(*(self.seen.get(p, {}).get(name, set()) for p in self.parents[commit]))
                node_seen[name] = parent_seen | set(state["assignments"])
                node_lineages[name] = {}
                for identifier, occurrences in state["assignments"].items():
                    key = (name, identifier)
                    self.first.setdefault(key, commit)
                    inherited = set().union(*(self.lineages.get(p, {}).get(name, {}).get(identifier, set())
                                              for p in self.parents[commit]))
                    # Relocation/reassignment continues an active episode. Absence on all
                    # actual parents starts a new episode, including prohibited reuse.
                    origins = inherited or {commit}
                    node_lineages[name][identifier] = origins
                    if not inherited:
                        self.episodes.setdefault(key, []).append(dict(origin=commit,
                            semantic_references=[o["semantic"] for o in occurrences],
                            assignment_locations=[o["location"] for o in occurrences], retired_at=[],
                            reuses_retired_identifier=identifier in parent_seen))
                for identifier in parent_seen - set(state["assignments"]):
                    if not state["complete"]:
                        continue
                    parent_origins = set().union(*(self.lineages.get(p, {}).get(name, {}).get(identifier, set())
                                                  for p in self.parents[commit]))
                    for episode in self.episodes.get((name, identifier), []):
                        if episode["origin"] in parent_origins and commit not in episode["retired_at"]:
                            episode["retired_at"].append(commit)
                for claim in state["claims"]:
                    provenance = claim["provenance"]
                    key = (name, claim["identifier"], provenance["path"], provenance.get("structural_locator"),
                           json.dumps(claim["raw"], sort_keys=True, ensure_ascii=True))
                    if key not in self.claim_keys:
                        self.claim_keys.add(key); self.claims.append(claim)
            self.lineages[commit], self.seen[commit] = node_lineages, node_seen

    def collect_approvals(self, commits):
        rule = self.declaration.get("approvals")
        if not rule:
            return
        seen = set()
        for commit in commits:
            try:
                tree = self.tree(commit)
            except _AcquisitionError:
                continue  # Required history acquisition already records this failure.
            for path in sorted(tree):
                if not _scoped(path, rule):
                    continue
                try:
                    blob, raw = self.blob(commit, path)
                    # Keep the first committed carrier of each blob; later unchanged
                    # copies cannot alter its dating or fabricate future authority.
                    if (path, blob) in seen:
                        continue
                    seen.add((path, blob))
                    parsed = _json_text(raw.decode("utf-8"))
                    approvals = parsed.get("approvals", [parsed]) if isinstance(parsed, dict) else parsed
                    if not isinstance(approvals, list):
                        raise ValueError("approval carrier must contain object/list/approvals list")
                    for index, approval in enumerate(approvals):
                        self.approval_records.append(dict(record=approval,
                            evidence=self.evidence(commit, path, blob, [1, raw.count(b"\n") + 1],
                                                   rule=dict(adapter="json", record_index=index))))
                except (_AcquisitionError, ValueError, TypeError, UnicodeError) as exc:
                    self.approval_records.append(dict(record=None,
                        evidence=dict(repository=self.result["repository"], revision=commit, path=path), error=str(exc)))

    def authority(self, authority_id, record):
        if authority_id not in self.authority_cache:
            entry = next((a for a in self.declaration.get("authorities", []) if a["authority_id"] == authority_id), None)
            try:
                if not entry or entry.get("dependency"):
                    raise _AcquisitionError("declared authority or verification dependency unavailable")
                acquired = self.blob(self.base, entry["path"])
                if not acquired:
                    raise _AcquisitionError("BASE authority artifact absent")
                blob, raw = acquired
                if _digest(raw) != entry["sha256"]:
                    raise _AcquisitionError("BASE authority digest mismatch")
                value = _json_text(raw.decode("utf-8"))
                if not isinstance(value, dict) or value.get("authority_id") != authority_id or value.get("authorized") is not True:
                    raise _AcquisitionError("BASE authority delegation not established")
                self.authority_cache[authority_id] = (value, self.evidence(self.base, entry["path"], blob), None)
            except (_AcquisitionError, ValueError, TypeError, UnicodeError) as exc:
                self.authority_cache[authority_id] = (None, entry or "VOID", str(exc))
        authority, evidence, error = self.authority_cache[authority_id]
        if error:
            return False, evidence, error
        permitted = (authority.get("repository") == record["repository"] and
                     record["namespace"] in authority.get("namespaces", []) and
                     record["operation"] in authority.get("operations", []))
        return permitted, evidence, None if permitted else "authority delegation excludes transition"

    def approval_completeness(self, approval, carrier, record):
        if not isinstance(approval, dict) or type(approval.get("schema_version")) is not int or approval["schema_version"] != 1 or approval.get("decision") not in ("APPROVED", "DENIED"):
            return "invalid approval schema/decision"
        for key in ("approval_id", "authority_id", "date", "trigger_commit"):
            if not isinstance(approval.get(key), str) or not approval[key].strip():
                return "missing " + key
        for block, fields in (("provenance", ("Agent", "Operator", "Model", "Relayed-from", "request")),
                ("reasoning", ("OBSERVED", "DERIVED", "PROPOSED", "why_old_binding_no_longer_holds", "falsifier"))):
            if not isinstance(approval.get(block), dict) or any(not isinstance(approval[block].get(f), str) or
                    not approval[block][f].strip() for f in fields):
                return "incomplete " + block
        scope = approval.get("scope")
        fields = ("repository", "namespace", "identifier", "previous_binding", "new_binding", "operation", "revision_range")
        if not isinstance(scope, dict) or any(f not in scope for f in fields):
            return "incomplete exact scope"
        if any(not isinstance(scope[f], str) or not scope[f] for f in ("repository", "namespace", "identifier", "operation")):
            return "invalid literal scope"
        for key in ("previous_binding", "new_binding"):
            bindings = scope[key]
            if bindings != "ABSENT" and (not isinstance(bindings, list) or not bindings or any(
                    not isinstance(b, dict) or set(b) != {"path", "structural_locator", "statement_sha256"} or
                    not all(isinstance(v, str) and v for v in b.values()) or
                    not re.fullmatch(r"[0-9a-f]{64}", b["statement_sha256"]) for b in bindings)):
                return "incomplete " + key
        interval, chain = scope["revision_range"], approval.get("chain")
        if not isinstance(interval, list) or len(interval) != 2 or not isinstance(chain, list) or not chain:
            return "incomplete revision range/chain"
        if any(not isinstance(s, str) or not _FULL_SHA.fullmatch(s) for s in interval + chain + [approval["trigger_commit"]]):
            return "chain/range requires full SHAs"
        if chain[-1] != approval["trigger_commit"]:
            return "chain does not terminate at trigger"
        try:
            if not re.match(r"^[0-9]{4}-[0-9]{2}-[0-9]{2}(?:T|$)", approval["date"]):
                return "approval requires ISO calendar date or datetime"
            date_text = approval["date"]
            date = datetime.fromisoformat(date_text[:-1] + "+00:00" if date_text.endswith("Z") else date_text)
            committed = datetime.fromisoformat(self.run_git("show", "-s", "--format=%cI", carrier).decode().strip())
            if date.date() > committed.date():
                return "approval date after committed carrier"
            for sha in interval + chain:
                if self.resolve(sha) != sha or not self.ancestry(sha, self.head):
                    return "approval evidence not reachable from head"
            if any(not self.ancestry(chain[i + 1], chain[i]) for i in range(len(chain) - 1)):
                return "broken ancestor chain"
            if not self.ancestry(chain[0], carrier):
                return "chain not anchored to committed carrier"
        except (_AcquisitionError, ValueError) as exc:
            return "approval chain/date unavailable: " + str(exc)
        return None

    def authorize(self, record, all_records):
        references, evaluated = [], []
        for item in self.approval_records:
            evidence, approval = item["evidence"], item["record"]
            # Only a newly committed artifact at/after this transition is a candidate.
            # An inherited old CREATE approval is not a wrong-scope new approval,
            # and never silently authorizes a future transition.
            if not self.ancestry(record["transition_commit"], evidence["revision"]):
                continue
            references.append(dict(evidence=evidence, approval=approval, acquisition_error=item.get("error")))
            error = item.get("error") or self.approval_completeness(approval, evidence["revision"], record)
            if error:
                evaluated.append(("VOID", [], error, False)); continue
            scope = approval["scope"]
            fields = [f for f in ("repository", "namespace", "identifier", "operation", "previous_binding", "new_binding")
                      if scope[f] != record[f]]
            lo, hi = scope["revision_range"]
            try:
                valid_range = (self.ancestry(lo, hi) and self.ancestry(lo, record["transition_commit"]) and
                               self.ancestry(record["transition_commit"], hi) and
                               self.ancestry(hi, evidence["revision"]) and
                               self.ancestry(approval["trigger_commit"], record["transition_commit"]))
                interval = set(self.run_git("rev-list", hi, "^" + lo).decode().split()) | {lo}
                # Exact range: every covered commit has exactly this binding transition;
                # approval artifacts and unrelated commits are not wildcard authority.
                for commit in interval:
                    covered = [r for r in all_records if r["transition_commit"] == commit and
                               r["operation"] not in ("NO_CHANGE", "REFERENCE_ONLY")]
                    if not covered or any(any(r[f] != record[f] for f in
                            ("repository", "namespace", "identifier", "operation", "previous_binding", "new_binding")) for r in covered):
                        valid_range = False
                if not valid_range:
                    fields.append("revision_range")
            except _AcquisitionError:
                fields.append("revision_range")
            if fields:
                evaluated.append(("INVALID_SCOPE", fields, None, False)); continue
            verified, authority_evidence, authority_error = self.authority(approval["authority_id"], record)
            references[-1]["authority_evidence"] = authority_evidence
            if not verified:
                evaluated.append(("VOID", [], authority_error, True)); continue
            evaluated.append(("EXPLICITLY_DENIED" if approval["decision"] == "DENIED" else "VERIFIED", [], None, False))
        record["authorization_reference"] = references or "VOID"
        if not evaluated:
            return
        priority = {"VOID": 0, "INVALID_SCOPE": 1, "VERIFIED": 2, "EXPLICITLY_DENIED": 3}
        best = max(evaluated, key=lambda x: priority[x[0]])
        record["authorization_status"], record["invalid_scope_fields"] = best[:2]
        if best[2]:
            record["findings"].append(dict(code="AUTHORIZATION_EVIDENCE_INCOMPLETE", detail=best[2]))
        if best[3]:
            record["unresolved_fields"].append("authorization_authority")
            record["coverage_status"], record["assessment_status"] = "PARTIAL", "NOT_ASSESSED"

    def make_record(self, ns, identifier, parent, child):
        before, after = self.state(parent)[ns["namespace"]], self.state(child)[ns["namespace"]]
        old, new = before["assignments"].get(identifier, []), after["assignments"].get(identifier, [])
        record = _empty_record(ns["namespace"], identifier, parent, child)
        record.update(repository=self.result["repository"], record_schema_version=ASSIGNMENT_SCHEMA,
                      assignment_declaration_reference=self.declaration_evidence,
                      declaration_version=ns["version"], history_boundary=self.history_boundary,
                      assessor=self.result["assessor"], observation_date=self.result["observation_date"],
                      previous_binding=_scope_bindings(old), new_binding=_scope_bindings(new),
                      introduced_by_merge_result=len(self.parents.get(child, [])) > 1)
        record["previous_raw_records"] = [o["raw_record"] for o in old] if before["complete"] else "VOID"
        record["new_raw_records"] = [o["raw_record"] for o in new] if after["complete"] else "VOID"
        record["previous_record_metadata"] = [o["metadata"] for o in old] if before["complete"] else "VOID"
        record["new_record_metadata"] = [o["metadata"] for o in new] if after["complete"] else "VOID"
        if not self.configured(ns):
            record.update(configuration_status="NOT_CONFIGURED", coverage_status="NOT_CONFIGURED",
                          gate_disposition="NOT_CONFIGURED", blocking=False)
            record["unresolved_fields"] = ["assignment_declaration"]
            return record
        record["configuration_status"] = "CONFIGURED"
        for state, occurrences, side in ((before, old, "previous"), (after, new, "new")):
            if state["complete"]:
                record[side + "_assignment_location"] = [o["location"] for o in occurrences] or "ABSENT"
                record["counts_before" if side == "previous" else "counts_after"] = len(occurrences)
                record[side + "_semantic_reference"] = ([o["semantic"] for o in occurrences] or "ABSENT") if state["semantic_complete"] else "VOID"
            else:
                record["unresolved_fields"].append("parent_state" if side == "previous" else "child_state")
                record["previous_binding" if side == "previous" else "new_binding"] = "VOID"
            record["findings"].extend(state["errors"])
        if isinstance(record["counts_before"], int) and isinstance(record["counts_after"], int):
            record["signed_difference"] = len(new) - len(old)
        old_counter, new_counter = Counter(_binding(o) for o in old), Counter(_binding(o) for o in new)
        if before["complete"] and after["complete"] and before["semantic_complete"] and after["semantic_complete"]:
            record["added_occurrences"] = sum((new_counter - old_counter).values())
            record["removed_occurrences"] = sum((old_counter - new_counter).values())
            refkey = lambda x: (x["evidence"]["path"], x["raw"])
            refs_before, refs_after = before["references"].get(identifier, []), after["references"].get(identifier, [])
            reference_change = Counter(refkey(x) for x in refs_before) != Counter(refkey(x) for x in refs_after)
            record["reference_counts"] = dict(before=len(refs_before), after=len(refs_after))
            if not old and not new:
                operation = "REFERENCE_ONLY" if reference_change or ns["kind"] == "LABEL" else "NO_CHANGE"
            elif not old:
                operation = "DUPLICATE" if len(new) > 1 else "CREATE"
            elif not new:
                operation = "DELETE"
            elif old_counter == new_counter:
                old_metadata = sorted(json.dumps(o["metadata"], sort_keys=True) for o in old)
                new_metadata = sorted(json.dumps(o["metadata"], sort_keys=True) for o in new)
                operation = ("METADATA_CHANGE" if old_metadata != new_metadata else
                             "REFERENCE_ONLY" if reference_change else "NO_CHANGE")
            elif len(old) > 1 and len(new) > 1 and old_counter != new_counter:
                remaining_old = [i for i, o in enumerate(old) if _binding(o) not in new_counter]
                remaining_new = [i for i, o in enumerate(new) if _binding(o) not in old_counter]
                if len(remaining_old) > 1 and len(remaining_new) > 1:
                    operation = "AMBIGUOUS_TRANSITION"
                    for pairing in itertools.islice(itertools.permutations(remaining_new), 121):
                        record["candidate_pairings"].append([dict(old=i, new=j) for i, j in zip(remaining_old, pairing)])
                    if len(record["candidate_pairings"]) > 120:
                        record["candidate_pairings"] = record["candidate_pairings"][:120]
                        record["findings"].append(dict(code="CANDIDATE_PAIRINGS_TRUNCATED", limit=120))
                    record["findings"].append("MULTIPLE_CANDIDATE_PAIRINGS")
                    record["pairing_selected"] = False
                else:
                    operation = "DUPLICATE"
            elif len(new) > 1:
                operation = "DUPLICATE"
            elif len(old) > 1:
                if not (new_counter - old_counter):
                    operation = "MULTIPLICITY_REDUCTION"
                else:
                    # Reducing count must not conceal a simultaneous replacement
                    # whose prior occurrence cannot be uniquely established.
                    operation = "AMBIGUOUS_TRANSITION"
                    record["candidate_pairings"] = [[dict(old=i, new=0)] for i in range(len(old))]
                    record["findings"].append("MULTIPLE_CANDIDATE_PAIRINGS")
                    record["pairing_selected"] = False
            else:
                relocated = _binding(old[0])[:2] != _binding(new[0])[:2]
                reassigned = old[0]["semantic"]["sha256"] != new[0]["semantic"]["sha256"]
                operation = ("RELOCATE_AND_REASSIGN" if reassigned and relocated else "REASSIGN" if reassigned else
                             "RELOCATE" if relocated else "METADATA_CHANGE" if old[0]["metadata"] != new[0]["metadata"] else
                             "REFERENCE_ONLY" if reference_change else "NO_CHANGE")
            record.update(operation=operation, coverage_status="COMPLETE", assessment_status="ASSESSED", gate_disposition="PASS")
            if len(new) > 1 or len(old) > 1:
                record["findings"].append("CARDINALITY_VIOLATION")
                # A repair reducing the resulting count to one is not blocked
                # by its former violation; an unchanged duplicate still HOLDs.
                record["baseline_cardinality_only"] = len(new) <= 1
        else:
            record["unresolved_fields"].extend(["semantic_references", "semantic_origin"] if
                not (before["semantic_complete"] and after["semantic_complete"]) else [])
        key = (ns["namespace"], identifier)
        origins = self.lineages.get(child if new else parent, {}).get(ns["namespace"], {}).get(identifier, set())
        earliest = self.first.get(key, "ABSENT")
        record["earliest_observed_assignment_commit"] = earliest
        record["first_identifier_assignment_commit"] = earliest if self.history_boundary == "COMPLETE" else "VOID"
        record["original_assignment_commit"] = (next(iter(origins)) if len(origins) == 1 else "VOID") if self.history_boundary == "COMPLETE" else "VOID"
        if record["operation"] == "AMBIGUOUS_TRANSITION":
            record["original_assignment_candidates"] = sorted(origins) if self.history_boundary == "COMPLETE" else "VOID"
            record["original_assignment_commit"] = "VOID"
            record["unresolved_fields"].append("paired_semantic_origin")
        if not old and not new and earliest == "ABSENT" and ns["kind"] == "LABEL":
            record["original_assignment_commit"] = "ABSENT"
        if not (before["semantic_complete"] and after["semantic_complete"] and before["complete"] and after["complete"]):
            record["original_assignment_commit"] = "VOID"
        if self.history_boundary != "COMPLETE":
            record["coverage_status"], record["assessment_status"] = "PARTIAL", "NOT_ASSESSED"
            record["unresolved_fields"].append("historical_origin")
        parents = self.parents.get(child, [])
        inherited = len(parents) > 1 and any(Counter(_binding(o) for o in self.state(p)[ns["namespace"]]["assignments"].get(identifier, [])) == new_counter
                    and self.state(p)[ns["namespace"]]["complete"] for p in parents)
        record["inherited_from_merge_parent"] = inherited
        record["introduced_by_merge_result"] = len(parents) > 1 and not inherited
        if record["operation"] == "CREATE" and identifier in self.seen.get(parent, {}).get(ns["namespace"], set()) and not inherited:
            record["findings"].append("FORBIDDEN_IDENTIFIER_REUSE")
        record["precedence_claims"] = [c for c in self.claims if c["namespace"] == ns["namespace"] and c["identifier"] == identifier
                                       and self.ancestry(c["provenance"]["revision"], child)]
        record["evidence_references"] = [self.declaration_evidence] + [o["location"] for o in old + new] + [
            x["evidence"] for x in before["references"].get(identifier, []) + after["references"].get(identifier, [])]
        try:
            body = self.run_git("show", "-s", "--format=%B", child).decode("utf-8", "replace")
            record["commit_assertions"] = [line for line in body.splitlines() if re.search(r"approv|authoriz|precedence", line, re.I)]
        except _AcquisitionError as exc:
            record["commit_assertions"] = "VOID"
            record["findings"].append(dict(code="COMMIT_ASSERTIONS_UNAVAILABLE", detail=str(exc)))
        return record

    def graph(self):
        """Fast complete DAG, with conservative partial-object fallback for known edges."""
        try:
            commits = self.run_git("rev-list", "--topo-order", "--reverse", self.head, self.base).decode().splitlines()
            in_range = set(self.run_git("rev-list", self.head, "^" + self.base).decode().splitlines())
            return commits, in_range
        except _AcquisitionError as exc:
            self.history_boundary = "REWRITTEN_OR_INCOMPLETE"
            self.result["findings"].append(dict(code="COMMIT_GRAPH_PARTIAL", detail=str(exc)))
        parents, complete, discovered = {}, set(), set()
        commits = []
        for tip in (self.base, self.head):
            stack = [(tip, False)]
            while stack:
                commit, ready = stack.pop()
                if commit in complete:
                    continue
                if ready:
                    complete.add(commit); commits.append(commit); continue
                if commit in discovered:
                    continue
                discovered.add(commit)
                try:
                    body = self.run_git("cat-file", "commit", commit).split(b"\n\n", 1)[0]
                    parents[commit] = [line[7:].decode("ascii") for line in body.splitlines() if line.startswith(b"parent ")]
                except _AcquisitionError:
                    parents[commit] = []  # This is an unavailable boundary, NOT a verified root.
                stack.append((commit, True))
                stack.extend((p, False) for p in reversed(parents[commit]))
        def reachable(tip):
            result, stack = set(), [tip]
            while stack:
                commit = stack.pop()
                if commit not in result:
                    result.add(commit); stack.extend(parents.get(commit, []))
            return result
        return commits, reachable(self.head) - reachable(self.base)

    def execute(self):
        self.base, self.head = self.resolve(self.base_arg), self.resolve(self.head_arg)
        self.result.update(base_tip=self.base, head=self.head)
        try:
            self.result["merge_base"] = self.run_git("merge-base", self.base, self.head).decode().strip()
        except _AcquisitionError:
            self.history_boundary = "REWRITTEN_OR_INCOMPLETE"
        self.validate_scope({"paths": [self.path], "exclusions": []})
        acquired = self.blob(self.base, self.path)
        if not acquired:
            record = _empty_record(parent=self.base, child=self.head)
            record.update(configuration_status="NOT_CONFIGURED", coverage_status="NOT_CONFIGURED",
                          gate_disposition="NOT_CONFIGURED", blocking=False,
                          unresolved_fields=["assignment_declaration"], history_boundary=self.history_boundary)
            self.result["records"] = [record]
            self.result["unresolved_fields"] = ["assignment_declaration"]
            self.result["findings"] = ["G4_NOT_CONFIGURED"]
            # Introducing a declaration is itself a migration, not immediate authority.
            candidates = self.run_git("rev-list", "--topo-order", "--reverse", self.head, "^" + self.base).decode().splitlines()
            changes = [dict(revision=c, operation="CREATE", declaration_blob=self.blob(c, self.path)[0])
                       for c in candidates if self.blob(c, self.path)]
            if changes:
                self.result["declaration_migration"].update(detected=True, separate_review_required=True,
                                                          gate_disposition="HOLD", changes=changes)
                self.result.update(gate_disposition="HOLD", blocking=True)
            return self.result
        blob, raw = acquired
        self.result["configuration_status"] = "INVALID"
        self.declaration_evidence = self.evidence(self.base, self.path, blob, [1, raw.count(b"\n") + 1])
        self.declaration_evidence["sha256"] = _digest(raw)
        self.result["declarations"] = [dict(raw=raw.decode("utf-8", "replace"), evidence=self.declaration_evidence)]
        self.declaration = _json_text(raw.decode("utf-8"))
        self.validate(self.declaration)
        self.result["repository"] = self.declaration["repository"]
        self.declaration_evidence = self.evidence(self.base, self.path, blob, [1, raw.count(b"\n") + 1])
        self.declaration_evidence.update(version=self.declaration["version"], sha256=_digest(raw), provenance=self.declaration["provenance"])
        self.result["declarations"] = [dict(declaration=self.declaration, evidence=self.declaration_evidence)]
        self.result.update(configuration_status="CONFIGURED", coverage_status="COMPLETE", assessment_status="ASSESSED", gate_disposition="PASS")
        if self.run_git("rev-parse", "--is-shallow-repository").decode().strip() == "true":
            self.history_boundary = "SHALLOW"
        graft_path = self.run_git("rev-parse", "--git-path", "info/grafts").decode().strip()
        if not os.path.isabs(graft_path):
            graft_path = os.path.join(self.repo, graft_path)
        if self.run_git("for-each-ref", "--format=%(refname)", "refs/replace").strip() or os.path.isfile(graft_path):
            self.history_boundary = "REWRITTEN_OR_INCOMPLETE"
            self.result["findings"].append("HISTORY_REPLACEMENT_OR_GRAFT_DETECTED")
        for required in self.declaration.get("history", {}).get("required_commits", []):
            try:
                if self.resolve(required) != required or not self.ancestry(required, self.head):
                    raise _AcquisitionError("required historical commit not in head ancestry")
            except _AcquisitionError as exc:
                self.history_boundary = "REWRITTEN_OR_INCOMPLETE"
                self.result["findings"].append(dict(code="REQUIRED_HISTORY_UNAVAILABLE", revision=required, detail=str(exc)))
        commits, in_range = self.graph()
        for commit in commits:
            try:
                body = self.run_git("cat-file", "commit", commit).split(b"\n\n", 1)[0]
                self.parents[commit] = [line[7:].decode("ascii") for line in body.splitlines() if line.startswith(b"parent ")]
            except _AcquisitionError as exc:
                self.parents[commit] = []
                self.unavailable_commits.add(commit)
                self.history_boundary = "REWRITTEN_OR_INCOMPLETE"
                self.result["findings"].append(dict(code="COMMIT_UNAVAILABLE", revision=commit, detail=str(exc)))
            if any(p not in commits for p in self.parents[commit]):
                self.history_boundary = "SHALLOW" if self.history_boundary == "SHALLOW" else "REWRITTEN_OR_INCOMPLETE"
            # States are acquired for every commit, not just endpoints. Any required
            # historic missing state makes a later apparent root origin unverified.
            if any(not s["complete"] or not s["semantic_complete"] for s in self.state(commit).values()):
                if self.history_boundary == "COMPLETE":
                    self.history_boundary = "INCOMPLETE_STATE"
        self.reconstruct_history(commits)
        try:
            reachable = [c for c in commits if self.ancestry(c, self.head)]
            self.collect_approvals(reachable)
        except _AcquisitionError as exc:
            self.result["findings"].append(dict(code="APPROVAL_ACQUISITION_PARTIAL", detail=str(exc)))
        for child in commits:
            if child not in in_range:
                continue
            if child in self.unavailable_commits:
                record = _empty_record(child=child)
                record.update(configuration_status="CONFIGURED", repository=self.result["repository"],
                              history_boundary=self.history_boundary, blocking=True,
                              unresolved_fields=["child_state", "historical_origin"])
                self.result["records"].append(record)
                continue
            parents = self.parents[child] or ["ABSENT"]
            try:
                previous_declaration = self.blob(child, self.path)
                if not previous_declaration or previous_declaration[0] != blob:
                    self.result["declaration_migration"]["changes"].append(dict(revision=child,
                        declaration_blob=previous_declaration[0] if previous_declaration else "ABSENT"))
            except _AcquisitionError as exc:
                self.result["findings"].append(dict(code="DECLARATION_STATE_UNAVAILABLE", revision=child, detail=str(exc)))
            for parent in parents:
                for ns in self.declaration["namespaces"]:
                    a, b = self.state(parent)[ns["namespace"]], self.state(child)[ns["namespace"]]
                    identifiers = set(a["assignments"]) | set(b["assignments"]) | set(a["references"]) | set(b["references"])
                    if not identifiers:
                        identifiers = {"VOID"}
                    for identifier in sorted(identifiers):
                        self.result["records"].append(self.make_record(ns, identifier, parent, child))
        if not self.result["records"]:
            for ns in self.declaration["namespaces"]:
                a = self.state(self.head)[ns["namespace"]]
                for identifier in sorted(set(a["assignments"]) | set(a["references"]) or {"VOID"}):
                    snapshot = self.make_record(ns, identifier, self.head, self.head)
                    snapshot["record_kind"] = "SNAPSHOT"
                    self.result["records"].append(snapshot)
        if not self.result["records"]:
            record = _empty_record(parent=self.base, child=self.head)
            record.update(configuration_status="NOT_CONFIGURED", coverage_status="NOT_CONFIGURED",
                          gate_disposition="NOT_CONFIGURED", blocking=False, unresolved_fields=["assignment_declaration"])
            self.result["records"].append(record)
        all_records = self.result["records"]
        for record in all_records:
            if record["configuration_status"] == "NOT_CONFIGURED":
                continue
            ns = next((n for n in self.declaration["namespaces"] if n["namespace"] == record["namespace"]), None)
            if ns is None:
                record["blocking"] = True
                continue
            operation = record["operation"]
            inherited = record.get("inherited_from_merge_parent", False)
            required = True if operation in ("REASSIGN", "RELOCATE_AND_REASSIGN") else ns.get("authorization_requirements", {}).get(operation) if operation in ("CREATE", "DELETE") else False
            record["authorization_required"] = required
            if required is None and not inherited:
                record["unresolved_fields"].append("authorization_requirements." + operation)
                record["findings"].append("PERMISSION_POLICY_UNDECLARED")
            if required and not inherited:
                self.authorize(record, all_records)
                if record["authorization_status"] != "VERIFIED":
                    record["findings"].append("REQUIRED_AUTHORIZATION_UNVERIFIED")
            # Compare every literal encountered on ancestors, including retired IDs.
            if ns["kind"] != "LABEL":
                historical = self.seen.get(record["transition_commit"], {}).get(ns["namespace"], set())
                prior_ids = self.seen.get(record["parent_commit"], {}).get(ns["namespace"], set())
                for other in sorted(historical):
                    dimension = _near_duplicate(record["identifier"], other)
                    active_ids = self.state(record["transition_commit"])[ns["namespace"]]["assignments"]
                    if dimension and (record["identifier"] in active_ids or other in active_ids):
                        introduced = record["identifier"] not in prior_ids or other not in prior_ids
                        record["findings"].append(dict(code="NEAR_DUPLICATE", identifiers=sorted([record["identifier"], other]), dimension=dimension))
                        record.setdefault("near_duplicate_introduced", False)
                        record["near_duplicate_introduced"] |= introduced
                        if introduced:
                            self.result["findings"].append(dict(code="NEAR_DUPLICATE", namespace=ns["namespace"],
                                identifiers=sorted([record["identifier"], other]), dimension=dimension,
                                transition_commit=record["transition_commit"]))
            blocking_codes = {"CARDINALITY_VIOLATION", "MULTIPLE_CANDIDATE_PAIRINGS", "FORBIDDEN_IDENTIFIER_REUSE",
                              "PERMISSION_POLICY_UNDECLARED", "REQUIRED_AUTHORIZATION_UNVERIFIED", "NEAR_DUPLICATE"}
            codes = {x if isinstance(x, str) else x["code"] for x in record["findings"]}
            if record.get("baseline_cardinality_only"):
                codes.discard("CARDINALITY_VIOLATION")
            if record["coverage_status"] == "PARTIAL" or record["operation"] == "VOID" or codes & blocking_codes:
                record["gate_disposition"] = "HOLD"
            # A merge-parent projection inherited from another parent is evidence,
            # not a new creation, but inheritance cannot waive an invalid current
            # multiplicity, near-duplicate, or ambiguous binding state.
            if inherited and record["coverage_status"] == "COMPLETE" and not codes & {
                    "CARDINALITY_VIOLATION", "NEAR_DUPLICATE", "MULTIPLE_CANDIDATE_PAIRINGS"}:
                record["gate_disposition"] = "PASS"
            record["blocking"] = record["gate_disposition"] == "HOLD"
        migration = self.result["declaration_migration"]
        if migration["changes"]:
            migration.update(detected=True, separate_review_required=True, gate_disposition="HOLD")
            self.result["findings"].append("DECLARATION_MIGRATION_REQUIRES_SEPARATE_REVIEW")
            changed_commits = {c["revision"] for c in migration["changes"]}
            for record in all_records:
                if record["transition_commit"] in changed_commits:
                    record["findings"].append("DECLARATION_MIGRATION_REQUIRES_SEPARATE_REVIEW")
                    record.update(gate_disposition="HOLD", blocking=True)
        for (namespace, identifier), first in sorted(self.first.items()):
            episodes = [dict(e) for e in self.episodes.get((namespace, identifier), [])]
            if self.history_boundary != "COMPLETE":
                for episode in episodes:
                    episode["earliest_observed_assignment_commit"] = episode["origin"]
                    episode["origin"] = "VOID"
                    episode["coverage_status"] = "PARTIAL"
            self.result["history"]["identifiers"].append(dict(namespace=namespace, identifier=identifier,
                first_identifier_assignment_commit=first if self.history_boundary == "COMPLETE" else "VOID",
                earliest_observed_assignment_commit=first, episodes=episodes))
        # Preserve each pinned claim once; never sort by or adjudicate asserted dates.
        unique_claims = {json.dumps(c, sort_keys=True, ensure_ascii=True): c for c in self.claims}
        self.result["history"].update(boundary=self.history_boundary, claims=list(unique_claims.values()),
                                      precedence_resolved_from_timestamps=False)
        self.result["unresolved_fields"] = sorted(set(self.result["unresolved_fields"]) | {
            f for r in all_records for f in r["unresolved_fields"]})
        if any(r["coverage_status"] == "PARTIAL" for r in all_records) or self.history_boundary != "COMPLETE":
            self.result.update(coverage_status="PARTIAL", assessment_status="NOT_ASSESSED")
        # An empty LABEL snapshot is reference evidence, not an assignment
        # declaration. It must not turn missing identifier extraction into PASS.
        kinds = {n["namespace"]: n["kind"] for n in self.declaration["namespaces"]}
        configured_records = [r for r in all_records if r["configuration_status"] == "CONFIGURED"
                              and not (kinds.get(r["namespace"]) == "LABEL"
                                       and r["identifier"] == "VOID")]
        if not configured_records:
            self.result.update(configuration_status="NOT_CONFIGURED", coverage_status="NOT_CONFIGURED",
                               assessment_status="NOT_ASSESSED", gate_disposition="NOT_CONFIGURED")
        elif any(r["configuration_status"] == "NOT_CONFIGURED" for r in all_records):
            self.result["configuration_status"] = "PARTIAL"
        if migration["detected"] or any(r["blocking"] for r in all_records):
            self.result.update(gate_disposition="HOLD", blocking=True)
        if any(isinstance(f, dict) and f.get("code") == "NEAR_DUPLICATE" for f in self.result["findings"]):
            self.result["operation"] = "NEAR_DUPLICATE"
            self.result["structural_operations"] = [dict(namespace=r["namespace"], identifier=r["identifier"],
                parent_commit=r["parent_commit"], transition_commit=r["transition_commit"], operation=r["operation"])
                for r in all_records]
        return self.result


def assess_assignments(repo, base, head="HEAD", declaration_path="ASSIGNMENT_DECLARATIONS.json",
                       repository=None, rename_threshold="50%"):
    """Return independently reconstructable G4 evidence, never inferred PASS on missing data.

    Declaration and authority are BASE-pinned; approvals are committed exact-scope
    evidence reachable from head. Full history states establish origins/retirements.
    See assignment-contract.md for adapters, approval schema and ABSENT/VOID semantics.
    """
    assessor = _AssignmentAssessor(repo, base, head, declaration_path, repository, rename_threshold)
    try:
        return assessor.execute()
    except (_AcquisitionError, ValueError, TypeError, KeyError, IndexError, UnicodeError, OSError, re.error) as exc:
        result = assessor.result
        invalid = result["configuration_status"] == "INVALID" or not isinstance(exc, (_AcquisitionError, OSError))
        result.update(configuration_status="INVALID" if invalid else result["configuration_status"],
                      coverage_status="PARTIAL", assessment_status="NOT_ASSESSED", gate_disposition="HOLD", blocking=True)
        result["findings"].append(dict(code="INVALID_DECLARATION" if invalid else "ACQUISITION_UNAVAILABLE", detail=str(exc)))
        result["unresolved_fields"].append("declaration" if invalid else "required_evidence")
        if not result["records"]:
            result["records"] = [_empty_record(parent=result["base_tip"], child=result["head"])]
        return result


def check(repo, base="main", remote="origin", id_regex=None, fetch=True, branch=None, id_assign_regex=None,
          routine_since=ROUTINE_SINCE, operator_since=OPERATOR_SINCE,
          assignment_declarations="ASSIGNMENT_DECLARATIONS.json", assignment_json=None):
    holds, notes = [], []
    gates = {"G1": "PASS", "G3": "PASS", "G4": "NOT_CONFIGURED", "G5": "PASS", "G10": "NOT_APPLICABLE"}
    if fetch:
        # all branch heads, not just base: shallow single-branch clones otherwise see no one else
        # Do not truncate full history: G4 requires origins, not a 200-commit window.
        git(repo, "fetch", "-q", remote, f"+refs/heads/*:refs/remotes/{remote}/*", ok=True)
    head_ref = f"{remote}/{base}" if git(repo, "rev-parse", "-q", "--verify", f"{remote}/{base}", ok=True) else base
    mb = git(repo, "merge-base", "HEAD", head_ref, ok=True)
    tip = git(repo, "rev-parse", head_ref)
    assignments = assess_assignments(repo, tip, declaration_path=assignment_declarations)
    if assignment_json:
        with open(assignment_json, "w", encoding="utf-8") as output:
            json.dump(assignments, output, indent=2, ensure_ascii=True); output.write("\n")
    declared_g4 = bool(assignments["declarations"] or assignments["blocking"])
    branch = branch or git(repo, "rev-parse", "--abbrev-ref", "HEAD")
    if branch in (base, "HEAD"):
        holds.append(f"on {branch}: work belongs on a branch")
    # already in base: HEAD is an ancestor of base (merged, or no new commits). A PR event processed
    # after its own merge would otherwise count the merge commit as "behind" (false HOLD, 2026-12-02).
    if mb and mb == git(repo, "rev-parse", "HEAD") and mb != tip:
        notes.append(f"already contained in {head_ref} (merged, or no new commits): nothing to submit; G1 not applied")
        if assignments["blocking"]:
            holds.append("G4 assignment assessment HOLD: invalid declaration or unavailable evidence")
            notes.append("gates: G4=HOLD; other gates NOT_APPLICABLE (already in base)")
        else:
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
    if declared_g4:
        gates["G4"] = assignments["gate_disposition"]
        if assignments["configuration_status"] == "PARTIAL" and not assignments["blocking"]:
            gates["G4"] = "PARTIAL(NOT_CONFIGURED)"
        notes.append("G4 declaration assessment: configuration=%s, coverage=%s, assessment=%s, records=%d" %
                     (assignments["configuration_status"], assignments["coverage_status"],
                      assignments["assessment_status"], len(assignments["records"])))
        if assignments["blocking"]:
            summary = ", ".join(sorted({r["operation"] for r in assignments["records"]
                                       if r.get("blocking", r["gate_disposition"] == "HOLD")}))
            holds.append("G4 assignment assessment HOLD: " + (summary or "declaration migration or unavailable evidence"))
        if assignments["declaration_migration"]["detected"]:
            notes.append("G4 declaration migration: trusted BASE rules retained; separate review required")
    else:
        notes.append("G4_NOT_CONFIGURED: semantic assignment declarations absent; legacy regex compatibility only")
    if not declared_g4 and (id_regex or id_assign_regex) and mb:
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
    p.add_argument("--assignment-declarations", default="ASSIGNMENT_DECLARATIONS.json",
                   help="BASE-pinned declaration interface path; does not create a declaration")
    p.add_argument("--assignment-json", metavar="FILE", help="write full declared assignment assessment JSON")
    a = p.parse_args()
    try:
        holds, notes = check(a.repo, a.base, a.remote, a.id_regex or None, not a.no_fetch, a.branch,
                             a.id_assign_regex or None, assignment_declarations=a.assignment_declarations,
                             assignment_json=a.assignment_json)
    except (RuntimeError, OSError) as e:
        print("ERROR", e); sys.exit(2)
    print("HOLD" if holds else "PASS")
    for x in holds + notes:
        print(" -", x)
    print(" - G2 CI, G6 repo rules, G7 destructive ops, G8 user decisions: checked by the agent, not here")
    sys.exit(1 if holds else 0)

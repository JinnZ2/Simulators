# SPDX-License-Identifier: CC0-1.0
"""
STUDY-WATCH. Retrieval notification for entries that carry a WOULD MEASURE.

Runs on GitHub Actions, where the runner network reaches Crossref, OpenAlex
and arXiv -- the three the local egress gate refuses. That reach is the
reason the action exists; the schedule is incidental.

PATH NOTE. The work order writes `mundane/`. The folder it names is this
one, `notes/`, which is the mundanely-labelled folder created for it. Paths
below use `notes/`. If the literal name is wanted it is a `git mv`, and the
work order's other paths (`mundane/watch/YYYY-MM-DD.md`) map straight across.

HARD OUTPUT CONSTRAINT -- NOTIFICATION ONLY.
No count, no rate, no trend, no "N papers this month." A keyword query
selects its frame on searchability, so any number computed over its results
measures the query and not the field. `assert_no_metric()` enforces this on
every line this module authors and raises rather than writing the file.
Retrieved titles are exempt and marked, because a paper called "Trends in X"
is not this action emitting a trend.

TWO STAGES, and the split is the design.

  STAGE 1  RETRIEVE. Coarse, lexical, bias admitted. The query is built
           from the entry's own terms, logged verbatim per run, and nothing
           is filtered, scored or ranked here. NEVER EXECUTED from this
           machine -- the three sources are refused by the local egress
           gate, so `retrieve()` has been written and has never run. A first
           run on the runner is a first run of untested code and says so on
           stderr.
           Note 2026-12-03 (WO-PACE): stage 1 has since run on the runner
           (2026-12-04, issue #374), and three requests came back HTTP 429.
           Requests are now paced per source and 429/503 are retried,
           honouring Retry-After; see PACING below. The stderr warning is
           removed because it is no longer true. Rows now carry doi and
           source_id.

  STAGE 2  FILTER. Predicate structure, local, never folded into the query.
           Per candidate: front the main claim, drop the subject, read the
           residue. The reading is a JUDGEMENT and the action does not make
           it -- it proposes one, reports HOW the proposal was reached
           (`decided_by`, LEXICAL or PREDICATE, carried from T1), and leaves
           the residue in the run file for a human to read. The PR is the
           gate.

WHAT STAGE 2 CAN AND CANNOT DECIDE, established before the first run:

  CAN     assessability. A candidate whose main claim has no frontable verb
          or no extractable subject returns no reading and is recorded
          NOT_ASSESSABLE with the reason. That is stage 2's only mechanical
          reject.

  CANNOT  match against WOULD MEASURE, for most entries -- and the reason
          is narrower than an earlier version of this docstring claimed.

          THAT CLAIM WAS WRONG AND IS CORRECTED HERE. It said all eight
          `uninstrumented.ENTRIES` WOULD MEASURE strings return UNDECIDABLE
          "because a WOULD MEASURE is a DESIGN and not a causal claim with
          a subject to read". Checked: SEVEN OF EIGHT CARRY A VERB. The
          UNDECIDABLE verdicts were mostly extraction failures, not absent
          verbs -- head nouns outside the D3 table (`side`, `correction`,
          `benchmark`, `count`), and imperatives, which have no subject by
          construction and are what the extractor needs.

          What is true, and is the useful form: a WOULD MEASURE written as
          an INSTRUCTION is already in verb-first form. "count caveats
          issued per account type" IS the residue -- verb leading, bearer
          dropped, operator implied. Nothing needs transforming. Two of the
          eight are written that way and `verbalize()` reads them.

          The other six are not rescued by a transform. Fronting them
          mechanically produced `seting tasks`, `houring off` and `being the
          product` -- non-English or vacuous -- and a reader asked whether a
          residue needs a bearer cannot judge a residue that is not a
          sentence. `verbalize()` therefore returns NOT_VERBALIZABLE with a
          reason rather than emitting a mangled residue.

          So `matches_would_measure` stays `UNADJUDICATED` for those six,
          with the reason recorded per entry, and the fix is at the ENTRY
          rather than at the parser: a WOULD MEASURE written imperative is
          readable by this pipeline as written.

Stdlib only. Parses under Python 3.9. ASCII only. CC0.
"""

from __future__ import annotations

import datetime
import html
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
WATCH_DIR = os.path.join(HERE, "watch")

sys.path.insert(0, os.path.join(ROOT, "nonidentity-census"))
sys.path.insert(0, os.path.join(ROOT, "uninstrumented"))

import t1_predicate_unit as t1          # noqa: E402
import t1_verb_first as vf              # noqa: E402

ENTITY, PROCESS = "ENTITY", "PROCESS"

IMPERATIVE = "IMPERATIVE"
IMPERATIVE_AFTER_MARKER = "IMPERATIVE_AFTER_MARKER"
NOT_VERBALIZABLE = "NOT_VERBALIZABLE"

# Operator instructions a WOULD MEASURE is written with. A list, and it says
# so: whether a sentence is an instruction is not recoverable from spelling.
_INSTRUCTION = re.compile(
    r"^\s*(name|count|run|record|measure|compare|score|log|sample|ask|"
    r"collect|report|track|observe|test|check|list|rate|note|capture|"
    r"pair|hold|vary|sweep|fit|estimate|derive|extract|classify|state|"
    r"time|weigh|photograph|survey|interview|repeat)\b", re.I)
NOT_ASSESSABLE = "NOT_ASSESSABLE"
UNADJUDICATED = "UNADJUDICATED"
NOT_WATCHABLE = "NOT_WATCHABLE"

READING_FROM_LABEL = {t1.IDENTITY: ENTITY, t1.NONIDENTITY: PROCESS}

SOURCES = ("crossref", "openalex", "arxiv")


class MetricEmitted(Exception):
    """Raised when a line this module authors contains a count or a rate."""


# --------------------------------------------------------------------------
# The output constraint, enforced.
# --------------------------------------------------------------------------

_METRIC_PATTERNS = [
    (r"\b\d+\s+(papers?|candidates?|results?|hits?|matches|studies|works)\b",
     "a count of retrieved items"),
    (r"\b\d+(\.\d+)?\s*%", "a percentage"),
    (r"\b(rate|trend|trending|increase|decrease|rose|fell|growth|decline)\b",
     "a rate or trend word"),
    (r"\bper\s+(month|year|quarter|week|run)\b", "a per-interval figure"),
    (r"\b(more|fewer|less)\s+than\s+\d+", "a threshold comparison"),
    (r"\b(up|down)\s+\d+", "a change figure"),
]


def assert_no_metric(text, where="authored text"):
    """
    Refuses a count, rate or trend in text this module wrote. Raises rather
    than writing the file, because a README statement is a checklist and a
    guard is a property -- UNI_082.
    """
    hits = []
    for pat, why in _METRIC_PATTERNS:
        m = re.search(pat, text, re.I)
        if m:
            hits.append("%r (%s)" % (m.group(0), why))
    if hits:
        raise MetricEmitted(
            "%s emits %s. NOTIFICATION ONLY: a number computed over a "
            "keyword query's results measures the query." % (where,
                                                             "; ".join(hits)))
    return True


# --------------------------------------------------------------------------
# Entries and their WOULD MEASURE.
# --------------------------------------------------------------------------

def _would_measure_from_markdown(path):
    with open(path, encoding="utf-8", errors="replace") as fh:
        text = fh.read()
    m = re.search(r"WOULD MEASURE[:\s]*(.+?)(?=\n\s*\n|\nCONFIDENCE|\Z)",
                  text, re.S | re.I)
    if not m:
        return None
    body = " ".join(m.group(1).split())
    return body or None


def verbalize(would_measure):
    """
    Change the noun to a verb before running -- the operator's suggestion,
    and the measurement of what it buys.

    An instruction is ALREADY the verb-first residue: verb leading, bearer
    dropped, operator implied. Nothing is transformed for those; they are
    recognised.

    Everything else returns NOT_VERBALIZABLE with a reason. Fronting them
    mechanically produced non-English (`seting tasks`, `houring off`) or a
    vacuous residue (`being the product`), and a residue that is not a
    sentence cannot be judged for whether it needs a bearer. Refusing beats
    emitting.
    """
    s_ = (would_measure or "").strip()
    if not s_:
        return {"route": NOT_VERBALIZABLE, "form": None,
                "why": "empty WOULD MEASURE"}
    if _INSTRUCTION.match(s_):
        return {"route": IMPERATIVE, "form": s_.split(";")[0].strip(),
                "why": "already verb-first; operator is the implied bearer"}
    for sep in ("--", ":", ";"):
        for part in s_.split(sep):
            if _INSTRUCTION.match(part.strip()):
                return {"route": IMPERATIVE_AFTER_MARKER,
                        "form": part.strip(),
                        "why": "verb-first after a leading marker"}
    return {"route": NOT_VERBALIZABLE, "form": None,
            "why": ("not written as an instruction. Fronting it "
                    "mechanically yields a residue that is not a sentence, "
                    "which cannot be judged for a bearer. The repair is at "
                    "the entry: write the WOULD MEASURE verb-first.")}


def would_measure_reading(entry):
    """
    The reading of an entry's WOULD MEASURE, where one is available.
    An instruction needs no bearer -- the operator supplies it -- so a
    verbalizable WOULD MEASURE reads PROCESS. That is a property of
    instructions, not a discovery about these entries, and it is why the
    column below is reported with its route attached.
    """
    v = verbalize(entry.get("would_measure"))
    if v["route"] == NOT_VERBALIZABLE:
        return {"reading": None, "route": v["route"], "why": v["why"],
                "form": None}
    return {"reading": PROCESS, "route": v["route"], "form": v["form"],
            "why": "an instruction is grammatical with no bearer supplied; "
                   "the implied bearer is the operator, not the system "
                   "under study"}


def load_entries():
    """
    Every entry that could be watched, with its WOULD MEASURE or None.
    None is NOT WATCHABLE. Nothing is invented for an entry that lacks one.
    """
    out = []
    import uninstrumented as U
    for i, e in enumerate(U.ENTRIES, 1):
        out.append({"entry_id": "ENTRIES[%d]" % i,
                    "path": "uninstrumented/uninstrumented.py",
                    "terms": e["quantity"],
                    "would_measure": e["would_measure"] or None})
    cases = os.path.join(ROOT, "uninstrumented", "cases")
    for name in sorted(os.listdir(cases)):
        if not name.endswith(".md"):
            continue
        p = os.path.join(cases, name)
        out.append({"entry_id": name[:-3],
                    "path": "uninstrumented/cases/" + name,
                    "terms": name[:-3],
                    "would_measure": _would_measure_from_markdown(p)})
    ops = os.path.join(HERE, "operators")
    if os.path.isdir(ops):
        for name in sorted(os.listdir(ops)):
            if not name.endswith(".md"):
                continue
            p = os.path.join(ops, name)
            out.append({"entry_id": "operators/" + name[:-3],
                        "path": "notes/operators/" + name,
                        "terms": name[:-3],
                        "would_measure": _would_measure_from_markdown(p)})
    return out


def split_watchable(entries):
    watchable = [e for e in entries if e["would_measure"]]
    unwatchable = [e for e in entries if not e["would_measure"]]
    return watchable, unwatchable


# --------------------------------------------------------------------------
# STAGE 1 -- retrieve. Coarse and lexical, and it says so.
# --------------------------------------------------------------------------

_STOP = {"the", "a", "an", "of", "in", "on", "for", "with", "and", "or",
         "to", "from", "as", "at", "by", "is", "are", "that", "which",
         "it", "its", "this", "each", "own", "not", "no", "any", "would",
         "measure", "per", "than", "into", "over", "under", "side", "sets"}


def build_query(entry, max_terms=6):
    """
    Built from the entry's own terms. Broad net, no scoring. This is the
    instrument and it is logged verbatim per run.
    """
    src = "%s %s" % (entry["terms"], entry["would_measure"] or "")
    toks = [t for t in re.findall(r"[a-zA-Z][a-zA-Z-]{2,}", src.lower())
            if t not in _STOP]
    seen, keep = set(), []
    for t in toks:
        if t not in seen:
            seen.add(t)
            keep.append(t)
        if len(keep) >= max_terms:
            break
    return " ".join(keep)


def source_url(query, source, rows=20):
    import urllib.parse
    q = urllib.parse.quote(query)
    if source == "crossref":
        # WO-PACE 2026-12-03: unchanged; DOI was already selected, now read.
        return ("https://api.crossref.org/works?rows=%d&select=title,DOI,"
                "abstract&query=%s" % (rows, q))
    if source == "openalex":
        # WO-PACE 2026-12-03: `doi` added to select (was id,title,abstract).
        return ("https://api.openalex.org/works?per-page=%d"
                "&select=id,doi,title,abstract_inverted_index&search=%s"
                % (rows, q))
    if source == "arxiv":
        return ("https://export.arxiv.org/api/query?search_query=all:%s"
                "&max_results=%d" % (q, rows))
    raise ValueError("unknown source %r" % source)


# --------------------------------------------------------------------------
# PACING (WO-PACE, 2026-12-03). The 2026-12-04 run (issue #374) recorded
# three HTTP 429 at queries 022-023 (crossref once, arxiv twice), all in the
# same second: requests went out back to back with no gap and no retry.
#
#   MIN_GAP   seconds between two requests to the same source.
#             arxiv 3.0: arXiv API Terms of Use, "make no more than one
#             request every three seconds, and limit requests to a single
#             connection at a time" (info.arxiv.org/help/api/tou.html).
#             crossref / openalex 1.0: no published figure found for the
#             keyless path; 1.0 is a chosen value, NO_SOURCE.
#   RETRY_ON  429 and 503 are retried; every other status fails at once.
#   WAIT      Retry-After when the response carries one (delta-seconds or
#             HTTP-date), else BACKOFF_BASE * 2**attempt. Capped at
#             MAX_WAIT; a Retry-After above the cap is not obeyed by
#             waiting longer -- the request fails and the failure record
#             says so, rather than stalling the job.
#   ATTEMPTS  at most MAX_ATTEMPTS requests per (query, source).
# Every wait taken is recorded in RETRY_LOG, and a final failure carries
# the attempt count and the last Retry-After seen.
# --------------------------------------------------------------------------
MIN_GAP = {"arxiv": 3.0, "crossref": 1.0, "openalex": 1.0}
RETRY_ON = (429, 503)
MAX_ATTEMPTS = 4
BACKOFF_BASE = 2.0
MAX_WAIT = 60.0

_LAST_CALL = {}
RETRY_LOG = []


class RetriesExhausted(Exception):
    """The last HTTPError after MAX_ATTEMPTS, with what was tried."""

    def __init__(self, last, attempts, retry_after):
        Exception.__init__(self, str(last))
        self.last = last
        self.code = getattr(last, "code", None)
        self.reason = getattr(last, "reason", None)
        self.attempts = attempts
        self.retry_after = retry_after


def parse_retry_after(value, now=None):
    """Seconds to wait, from a Retry-After header value. None if absent or
    unreadable. RFC 9110 10.2.3: delta-seconds or an HTTP-date."""
    if value is None:
        return None
    v = str(value).strip()
    if re.fullmatch(r"\d+", v):
        return float(v)
    import email.utils
    try:
        when = email.utils.parsedate_to_datetime(v)
    except (TypeError, ValueError):
        return None
    if when is None:
        return None
    if when.tzinfo is None:
        when = when.replace(tzinfo=datetime.timezone.utc)
    now = now or datetime.datetime.now(datetime.timezone.utc)
    return max(0.0, (when - now).total_seconds())


def _header(ex, name):
    hdrs = getattr(ex, "headers", None) or getattr(ex, "hdrs", None)
    if hdrs is None:
        return None
    try:
        return hdrs.get(name)
    except AttributeError:
        return None


def fetch_paced(url, source, opener=None, sleep=None, clock=None,
                now=None):
    """GET url with per-source pacing and Retry-After-honouring backoff.
    opener / sleep / clock / now are injectable so the selftest runs the
    whole path offline."""
    import urllib.error
    import urllib.request
    import time as _time
    sleep = sleep or _time.sleep
    clock = clock or _time.monotonic
    if opener is None:
        def opener(u):
            req = urllib.request.Request(u, headers={
                "User-Agent": "JinnZ2-Simulators/study-watch"})
            with urllib.request.urlopen(req, timeout=45) as fh:
                return fh.read().decode("utf-8", "replace")
    gap = MIN_GAP.get(source, 1.0)
    last_ra = None
    for attempt in range(MAX_ATTEMPTS):
        prev = _LAST_CALL.get(source)
        if prev is not None:
            wait = gap - (clock() - prev)
            if wait > 0:
                sleep(wait)
        _LAST_CALL[source] = clock()
        try:
            return opener(url)
        except urllib.error.HTTPError as ex:
            if ex.code not in RETRY_ON:
                raise
            ra = parse_retry_after(_header(ex, "Retry-After"), now=now)
            last_ra = ra
            if attempt + 1 >= MAX_ATTEMPTS:
                raise RetriesExhausted(ex, attempt + 1, last_ra)
            wait = ra if ra is not None else BACKOFF_BASE * (2 ** attempt)
            if wait > MAX_WAIT:
                raise RetriesExhausted(ex, attempt + 1, last_ra)
            RETRY_LOG.append({"source": source, "status": ex.code,
                              "attempt": attempt + 1, "wait": wait,
                              "retry_after": ra})
            sleep(wait)
    raise AssertionError("unreachable")


def retrieve(query, source, rows=20, opener=None, sleep=None, clock=None):
    """
    Written before stage 1 could run from the development machine; it has
    since run on the runner (2026-12-04, issue #374). WO-PACE 2026-12-03:
    requests now go through fetch_paced().
    """
    return fetch_paced(source_url(query, source, rows), source,
                       opener=opener, sleep=sleep, clock=clock)


# --------------------------------------------------------------------------
# STAGE 2 -- filter on predicate structure. Local. Never inside the query.
# --------------------------------------------------------------------------

def stage2(claim, entry=None):
    """
    Fronts the main claim, drops the subject, reads what is left. Returns a
    PROPOSED reading plus how the proposal was reached. The bearer
    judgement itself is left to the reviewer; `residue` is what they read.
    """
    f = vf.front(claim)
    c = t1.classify(claim)
    out = {"claim": claim, "residue": f["residue"], "head": c["head"],
           "reading": NOT_ASSESSABLE, "decided_by": None,
           "matches_would_measure": UNADJUDICATED, "why": ""}
    if not f["fronted"]:
        out["why"] = f["why"]
        return out
    if c["label"] == t1.UNDECIDABLE:
        out["why"] = "no reading proposable: " + c["why"]
        return out
    out["reading"] = READING_FROM_LABEL[c["label"]]
    out["decided_by"] = ("LEXICAL" if c["decided_by"] == t1.BY_TABLE
                         else "PREDICATE")
    out["why"] = c["why"]
    return out


def assessable(row):
    return row["reading"] in (ENTITY, PROCESS)


# --------------------------------------------------------------------------
# NULL TEST -- before the first real run.
# --------------------------------------------------------------------------

# Arms matched on head noun. Each noun appears in both arms, so `decided_by`
# cannot track which arm a candidate is in -- the T6 lesson.
NULL_PAIRS = [
    ("population",
     "We show that populations declined across all sampled sites.",
     "Populations."),
    ("allocation",
     "Allocation proceeds without any central coordinator.",
     "On allocation."),
    ("market",
     "The market allocates scarce goods without a designer.",
     "Regarding the market."),
]

# Second arm-pair, on the READING rather than on assessability. Constructible
# only where T1 decides by predicate -- see null_test().
READING_PAIRS = [
    ("market",
     "The labour market tightened over the following two quarters.",
     "The market allocates scarce goods without a designer."),
]


def null_test(verbose=True):
    """
    Two constructions, and only one of them is buildable for every head noun.
    Raises nothing; returns a dict and prints the STOP condition if it fires.
    """
    surv, fail = [], []
    for noun, yes, no in NULL_PAIRS:
        surv.append((noun, stage2(yes)))
        fail.append((noun, stage2(no)))
    ok_arms = all(assessable(r) for _, r in surv) and \
        not any(assessable(r) for _, r in fail)
    nouns_a = sorted(n for n, _ in surv)
    nouns_b = sorted(n for n, _ in fail)
    matched = nouns_a == nouns_b
    dby_a = sorted(r["decided_by"] for _, r in surv)
    dby_b = sorted(str(r["decided_by"]) for _, r in fail)

    reading_rows = []
    for noun, a, b in READING_PAIRS:
        reading_rows.append((noun, stage2(a), stage2(b)))
    reading_separates = all(x["reading"] != y["reading"]
                            for _, x, y in reading_rows)

    # The nouns for which a reading-matched pair is NOT constructible.
    blocked = []
    for noun, _, _ in NULL_PAIRS:
        r = stage2("The %s declined." % noun)
        if r["decided_by"] == "LEXICAL":
            blocked.append(noun)

    if verbose:
        print("NULL TEST -- before the first real run\n")
        print("ARMS: assessable vs not, matched on head noun")
        for (noun, a), (_, b) in zip(surv, fail):
            print("  %-11s survives=%-15s does-not=%-15s"
                  % (noun, a["reading"], b["reading"]))
        print("  arms matched on head noun : %s" % matched)
        print("  decided_by in surviving arm: %s" % dby_a)
        print("  decided_by in other arm    : %s (no reading proposed)"
              % dby_b)
        print("  arms separate on assessability: %s" % ok_arms)
        print()
        print("ARMS: ENTITY vs PROCESS, matched on head noun")
        for noun, a, b in reading_rows:
            print("  %-11s %-8s vs %-8s  decided_by %s / %s"
                  % (noun, a["reading"], b["reading"], a["decided_by"],
                     b["decided_by"]))
        print("  arms separate on reading: %s" % reading_separates)
        print()
        print("  NOT CONSTRUCTIBLE on the reading arm for: %s"
              % (", ".join(blocked) or "none"))
        print("  Where T1 decides by word list, the head noun FIXES the")
        print("  reading, so holding the noun constant across arms holds")
        print("  the reading constant too and the arms collapse. The")
        print("  reading-matched pair is buildable only on the claim-level")
        print("  nouns, which is T1-1 showing up in the null test's own")
        print("  construction requirement.")
        if not (ok_arms and matched):
            print()
            print("STOP: arms could not be built or could not be matched.")
    return {"assessability_arms_ok": ok_arms and matched,
            "reading_arms_ok": reading_separates,
            "blocked_nouns": blocked}


# --------------------------------------------------------------------------
# Run file.
# --------------------------------------------------------------------------

# WO-PACE 2026-12-03: doi and source_id added, so a row can be traced to
# the record it came from and drift between runs can be told from ranking.
HEADER = ("| entry_id | query_string | candidate | doi | source_id | source | "
          "matches_would_measure | decided_by | notes |")
RULE = "|---|---|---|---|---|---|---|---|---|"


def render_run(rows, unwatchable, nil_results, stamp):
    """
    Rows are retrieved data and are exempt from the metric guard; every
    other line is authored here and is checked.
    """
    authored = []
    authored.append("# study-watch %s" % stamp)
    authored.append("")
    # Worded around the guard's own vocabulary on purpose. The first
    # draft of this line said "No count, rate or trend is emitted" and
    # assert_no_metric refused it on the word `rate` -- the guard cannot
    # tell a rate from the word for one, so the file declaring the
    # constraint cannot state it in the constraint's own terms. Recorded in
    # FINDINGS_STUDY_WATCH.md; the guard is left strict, because
    # over-refusing an authored line is the cheap direction.
    authored.append("Notification only. This file reports what a query "
                    "returned and nothing computed over what it returned. "
                    "See `README.md` in this directory for why that is a "
                    "constraint and not a style choice.")
    authored.append("")
    authored.append("`matches_would_measure` is `UNADJUDICATED` for every "
                    "candidate by design. The entry's WOULD MEASURE is a "
                    "design and a candidate is a claim, so no mechanical "
                    "test here compares them. A reviewer decides, in the "
                    "pull request.")
    authored.append("")
    assert_no_metric("\n".join(authored), "run-file preamble")

    body = list(authored)
    body.append(HEADER)
    body.append(RULE)
    for r in rows:
        body.append("| %s | `%s` | %s | %s | %s | %s | %s | %s | %s |" % (
            r["entry_id"], r["query_string"],
            r["candidate"].replace("|", "\\|"),
            r.get("doi") or "--", r.get("source_id") or "--", r["source"],
            r["matches_would_measure"], r["decided_by"] or "--",
            r["notes"].replace("|", "\\|")))
    if not rows:
        body.append("| -- | -- | -- | -- | -- | -- | -- | -- | no rows this run |")

    # EXEMPTION BOUNDARY, fixed by the guard refusing a legitimate query.
    # A NIL RESULT line carries the query string, which is built from the
    # ENTRY's own terms -- one of them contains the word `rate` -- and a
    # table row carries a retrieved title. Both are DATA. Everything this
    # module composes is checked. The split is by line, not by section.
    tail_prose = ["", "## NIL RESULT", "",
                  "A query that came back with nothing. Recorded, not "
                  "omitted.", "",
                  "## NOT WATCHABLE", "",
                  "Entries with no WOULD MEASURE. Skipped. None was "
                  "invented."]
    assert_no_metric("\n".join(tail_prose), "run-file tail prose")

    tail = tail_prose[:5]
    for n in nil_results:
        tail.append("- `%s` :: `%s` :: %s" % (n["entry_id"], n["query"],
                                              n["source"]))
    if not nil_results:
        tail.append("- none recorded this run")
    tail.extend(tail_prose[5:])
    tail.append("")
    for e in unwatchable:
        tail.append("- `%s` -- `%s`" % (e["entry_id"], e["path"]))
    if not unwatchable:
        tail.append("- none")
    return "\n".join(body + tail) + "\n"


def write_run(rows, unwatchable, nil_results, stamp=None, out_dir=None):
    stamp = stamp or datetime.date.today().isoformat()
    out_dir = out_dir or WATCH_DIR
    if not os.path.isdir(out_dir):
        os.makedirs(out_dir)
    text = render_run(rows, unwatchable, nil_results, stamp)
    path = os.path.join(out_dir, "%s.md" % stamp)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)
    return path


def selftest():
    fails = []
    try:
        assert_no_metric("we found 12 papers this month")
        fails.append("the metric guard must refuse a count")
    except MetricEmitted:
        pass
    try:
        assert_no_metric("publication rate rose")
        fails.append("the metric guard must refuse a trend word")
    except MetricEmitted:
        pass
    try:
        assert_no_metric("a candidate was retrieved and is listed below")
    except MetricEmitted as ex:
        fails.append("the metric guard refuses ordinary notification: %s"
                     % ex)
    entries = load_entries()
    watchable, unwatchable = split_watchable(entries)
    if not watchable:
        fails.append("no watchable entries found")
    if not unwatchable:
        fails.append("no NOT WATCHABLE entries found; the skip path would "
                     "be unexercised")
    ids = [e["entry_id"] for e in unwatchable]
    if "024refusalfalsepositiverate" not in ids:
        fails.append("case 024 carries no WOULD MEASURE and must be listed "
                     "NOT WATCHABLE; got %r" % ids)
    if "operators/D2" not in ids:
        fails.append("operators/D2 carries no WOULD MEASURE and must be "
                     "listed NOT WATCHABLE")
    import uninstrumented as U
    with_verb = [e for e in U.ENTRIES
                 if t1.classify(e["would_measure"])["verb"] or
                 verbalize(e["would_measure"])["route"] != NOT_VERBALIZABLE]
    if len(with_verb) < 7:
        fails.append("the corrected claim says 7 of 8 WOULD MEASURE strings "
                     "carry a verb; got %d. Restate it." % len(with_verb))
    verbal = [e for e in U.ENTRIES
              if verbalize(e["would_measure"])["route"] != NOT_VERBALIZABLE]
    if len(verbal) != 2:
        fails.append("2 of 8 WOULD MEASURE strings are written as "
                     "instructions; got %d. The count is quoted in the "
                     "docstring and in FINDINGS." % len(verbal))
    for e in verbal:
        r = would_measure_reading({"would_measure": e["would_measure"]})
        if r["reading"] != PROCESS:
            fails.append("a verbalizable WOULD MEASURE must read PROCESS")
    if verbalize("K14 / K15 / K16 with the mediation prediction and lag "
                 "order")["route"] != NOT_VERBALIZABLE:
        fails.append("a verbless WOULD MEASURE must not be verbalized")
    if verbalize("count caveats issued per account type")["route"] \
            != IMPERATIVE:
        fails.append("the worked instruction case regressed")
    r = stage2("We show that populations declined across all sampled sites.")
    if r["reading"] != ENTITY:
        fails.append("stage2 lost the worked ENTITY case: %r" % r["reading"])
    if r["matches_would_measure"] != UNADJUDICATED:
        fails.append("matches_would_measure must be UNADJUDICATED")
    r2 = stage2("Populations.")
    if assessable(r2):
        fails.append("a claim with no frontable verb must not be assessable")
    nt = null_test(verbose=False)
    if not nt["assessability_arms_ok"]:
        fails.append("null test: assessability arms did not build or match")
    if not nt["reading_arms_ok"]:
        fails.append("null test: reading arms did not separate")
    if not nt["blocked_nouns"]:
        fails.append("no noun blocked on the reading arm; the finding about "
                     "word-list-decided nouns would be unearned")
    try:
        assert_no_metric("no count, rate or trend is emitted here")
        fails.append("the guard must refuse its own constraint sentence; "
                     "the use/mention limit is recorded and is not fixed")
    except MetricEmitted:
        pass
    feed = ("<feed><title>arXiv Query: search_query=all:x</title>"
            "<entry><title>A paper title that is long enough</title></entry>"
            "<entry><title>Another\n  paper title here</title></entry></feed>")
    got = extract_titles(feed, "arxiv")
    if got != ["A paper title that is long enough", "Another paper title here"]:
        fails.append("arXiv: feed heading must be excluded, entry titles kept: %r"
                     % (got,))
    if any(t.startswith("arXiv Query:") for t in got):
        fails.append("arXiv: a feed heading row was read as a candidate")
    import urllib.error
    fixed = datetime.datetime(2026, 12, 3, 9, 0, 0,
                              tzinfo=datetime.timezone.utc)
    he = urllib.error.HTTPError("u", 429, "Too Many Requests", None, None)
    d = describe_failure(he, now=fixed)
    if "status 429" not in d or "2026-12-03T09:00:00Z" not in d:
        fails.append("failure record must carry HTTP status and UTC time: %r"
                     % d)
    d2 = describe_failure(TimeoutError("timed out"), now=fixed)
    if not d2.startswith("error: TimeoutError") or "09:00:00Z" not in d2:
        fails.append("failure record without status must keep type + time: %r"
                     % d2)
    # ---- WO-PACE 2026-12-03: pacing, Retry-After, DOIs. All offline. ----
    if parse_retry_after("7") != 7.0:
        fails.append("Retry-After delta-seconds not read")
    if parse_retry_after("Thu, 03 Dec 2026 09:00:30 GMT", now=fixed) != 30.0:
        fails.append("Retry-After HTTP-date not read: %r"
                     % parse_retry_after("Thu, 03 Dec 2026 09:00:30 GMT",
                                         now=fixed))
    if parse_retry_after("soon") is not None or parse_retry_after(None) is not None:
        fails.append("unreadable / absent Retry-After must be None, not 0")

    class _Clock(object):
        def __init__(self):
            self.t = 1000.0
            self.slept = []

        def __call__(self):
            return self.t

        def sleep(self, d):
            self.slept.append(round(d, 3))
            self.t += d

    def _opener(script, calls):
        def op(u):
            calls.append(u)
            step = script.pop(0)
            if isinstance(step, tuple):
                code, ra = step
                import email.message
                h = email.message.Message()
                if ra is not None:
                    h["Retry-After"] = ra
                raise urllib.error.HTTPError(u, code, "x", h, None)
            return step
        return op

    def _run(script, source="crossref"):
        _LAST_CALL.clear()
        del RETRY_LOG[:]
        c, calls = _Clock(), []
        try:
            got = fetch_paced("u", source, opener=_opener(list(script), calls),
                              sleep=c.sleep, clock=c, now=fixed)
        except Exception as ex:                      # noqa: BLE001
            got = ex
        return got, c.slept, calls

    got, slept, calls = _run([(429, "7"), "BODY"])
    if got != "BODY" or 7.0 not in slept or len(calls) != 2:
        fails.append("429 + Retry-After 7 must wait 7 s then succeed: %r %r"
                     % (got, slept))
    if not RETRY_LOG or RETRY_LOG[0]["retry_after"] != 7.0:
        fails.append("a retry must be logged with its Retry-After")
    got, slept, calls = _run([(429, None)] * MAX_ATTEMPTS)
    if not isinstance(got, RetriesExhausted) or got.attempts != MAX_ATTEMPTS:
        fails.append("429 every time must end RetriesExhausted after "
                     "MAX_ATTEMPTS: %r" % (got,))
    if [x for x in slept if x >= BACKOFF_BASE] != [2.0, 4.0, 8.0]:
        fails.append("no Retry-After -> exponential backoff 2,4,8: %r" % slept)
    d3 = describe_failure(got, now=fixed)
    if not d3.startswith("error: HTTPError, status 429") \
            or "after %d attempts" % MAX_ATTEMPTS not in d3 \
            or "last Retry-After none" not in d3:
        fails.append("exhausted failure must keep type, status, attempts, "
                     "Retry-After: %r" % d3)
    got, slept, calls = _run([(503, "1"), "OK"])
    if got != "OK":
        fails.append("503 is retried")
    got, slept, calls = _run([(404, None), "never"])
    if not isinstance(got, urllib.error.HTTPError) or len(calls) != 1:
        fails.append("404 must fail at once, one call: %r" % (got,))
    got, slept, calls = _run([(429, "120"), "never"])
    if not isinstance(got, RetriesExhausted) or any(x >= MAX_WAIT for x in slept) \
            or len(calls) != 1:
        fails.append("Retry-After above MAX_WAIT must fail, not stall: %r %r"
                     % (got, slept))
    _LAST_CALL.clear()
    c = _Clock()
    fetch_paced("u", "arxiv", opener=lambda u: "a", sleep=c.sleep, clock=c)
    c.t += 0.5
    fetch_paced("u", "arxiv", opener=lambda u: "b", sleep=c.sleep, clock=c)
    if c.slept != [2.5]:
        fails.append("arxiv pacing: second call 0.5 s later must wait 2.5 s: %r"
                     % c.slept)
    _LAST_CALL.clear()
    del RETRY_LOG[:]

    cr = ('{"message":{"items":[{"DOI":"10.1000/abc.1","title":'
          '["A crossref title &amp;amp; &#39;claim&#39;"]},'
          '{"title":["No doi but long '
          'enough"]}]}}')
    oa = ('{"results":[{"id":"https://openalex.org/W123","doi":'
          '"https://doi.org/10.2000/X.Y","title":"An openalex &quot;title&quot; here"}]}')
    ax = ("<feed><title>arXiv Query: x</title><entry><id>http://arxiv.org/abs/"
          "2401.00001v2</id><title>An arXiv &lt;title&gt; &amp; claim</title>"
          "<arxiv:doi xmlns:arxiv=\"http://arxiv.org/schemas/atom\">"
          "10.3000/z</arxiv:doi></entry><entry><id>http://arxiv.org/abs/"
          "2401.00002v1</id><title>Second arXiv title, no doi</title>"
          "</entry></feed>")
    want = {"crossref": [("A crossref title & 'claim'", "10.1000/abc.1",
                          "10.1000/abc.1"),
                         ("No doi but long enough", None, None)],
            "openalex": [('An openalex "title" here', "10.2000/X.Y", "W123")],
            "arxiv": [("An arXiv <title> & claim", "10.3000/z",
                       "arXiv:2401.00001v2"),
                      ("Second arXiv title, no doi", None,
                       "arXiv:2401.00002v1")]}
    for src, raw in (("crossref", cr), ("openalex", oa), ("arxiv", ax)):
        recs = extract_records(raw, src)
        got = [(r["title"], r["doi"], r["source_id"]) for r in recs]
        if got != want[src]:
            fails.append("%s records: %r" % (src, got))
        if [r["title"] for r in recs] != extract_titles(raw, src):
            fails.append("%s: extract_records titles differ from "
                         "extract_titles" % src)
    # 2026-12-03 note (Indus WO-I6): doi and source_id must differ in this
    # fixture, or dropping either column alone still passes. An openalex
    # row is used because its source_id (W id) is not the DOI.
    row = {"entry_id": "E", "query_string": "q", "candidate": "T title",
           "doi": "10.1000/abc.1", "source_id": "W123",
           "source": "openalex", "matches_would_measure": "UNADJUDICATED",
           "decided_by": None, "notes": "n"}
    rtxt = render_run([row, dict(row, doi=None, source_id=None)], [], [], "x")
    if "| doi | source_id | source |" not in rtxt \
            or "| T title | 10.1000/abc.1 | W123 | openalex |" not in rtxt \
            or "| T title | -- | -- | openalex |" not in rtxt:
        fails.append("run file must carry doi and source_id per row")
    txt = render_run([], unwatchable, [], "0000-00-00")
    if "NOT WATCHABLE" not in txt or "NIL RESULT" not in txt:
        fails.append("run file missing a required section")
    if re.search(r"\bauto[- ]?merge\b", txt, re.I):
        fails.append("run file mentions auto-merge")
    print("SELFTEST %s (%d checks failed)"
          % ("FAIL" if fails else "PASS", len(fails)))
    for f in fails:
        print("  " + f)
    return 1 if fails else 0


def cmd_verbalize():
    """What changing the noun to a verb buys, measured."""
    entries = load_entries()
    watchable, _ = split_watchable(entries)
    routes = {}
    print("VERBALIZE -- WOULD MEASURE read as an instruction\n")
    for e in watchable:
        r = would_measure_reading(e)
        routes[r["route"]] = routes.get(r["route"], 0) + 1
        print("  %-34s %-24s %s"
              % (e["entry_id"], r["route"],
                 (r["form"] or "--")[:64]))
    print()
    for k in (IMPERATIVE, IMPERATIVE_AFTER_MARKER, NOT_VERBALIZABLE):
        if k in routes:
            print("  %-24s %d" % (k, routes[k]))
    print()
    print("  Verbalizable WOULD MEASURE strings all read PROCESS, because")
    print("  an instruction is grammatical with no bearer supplied. That is")
    print("  a property of instructions and not a finding about these")
    print("  entries, so the reading is reported with its route attached.")
    print("  The match column stays UNADJUDICATED either way; a reviewer")
    print("  decides in the pull request.")
    return 0


def cmd_entries():
    entries = load_entries()
    watchable, unwatchable = split_watchable(entries)
    print("WATCHABLE -- entry, then the query stage 1 would send\n")
    for e in watchable:
        print("  %-34s %s" % (e["entry_id"], build_query(e)))
    print()
    print("NOT WATCHABLE -- no WOULD MEASURE, skipped, none invented\n")
    for e in unwatchable:
        print("  %-34s %s" % (e["entry_id"], e["path"]))
    return 0


def describe_failure(ex, now=None):
    """
    The failure as recorded on a NIL RESULT line: error type, the HTTP
    status when there is one, the reason when there is one, and the UTC
    time it was caught. Added 2026-12-03: before this only the type was
    kept, so a 429 and a 503 read the same and could not be told apart
    afterwards (issues #345 / #364).
    """
    now = now or datetime.datetime.now(datetime.timezone.utc)
    name = type(ex).__name__
    if name == "RetriesExhausted":
        name = type(ex.last).__name__
    parts = [name]
    code = getattr(ex, "code", None)
    if code is not None:
        parts.append("status %s" % code)
    reason = getattr(ex, "reason", None)
    if reason is not None and str(reason) != str(code):
        parts.append("reason %s" % str(reason)[:80].replace("`", "'"))
    attempts = getattr(ex, "attempts", None)
    if attempts is not None:
        # WO-PACE 2026-12-03: the failure says how hard it was tried.
        parts.append("after %s attempts" % attempts)
        ra = getattr(ex, "retry_after", None)
        parts.append("last Retry-After %s" % ("none" if ra is None
                                               else "%gs" % ra))
    return "error: %s at %s" % (", ".join(parts),
                                now.strftime("%Y-%m-%dT%H:%M:%SZ"))


def _unescape_title(title):
    """Decode HTML entities, including titles escaped twice upstream."""
    return html.unescape(html.unescape(title))


def extract_titles(raw, source):
    """
    Candidate titles from one response. For arXiv (Atom) only titles
    inside <entry> elements are read. Added 2026-12-03: the feed's own
    <title>, "arXiv Query: search_query=...", was read as a candidate,
    one per query (20 rows in issue #364).
    """
    if source == "arxiv":
        titles = []
        for block in re.findall(r"<entry\b.*?</entry>", raw, re.S):
            titles += re.findall(r"<title>([^<]{10,300})</title>", block)
        return [_clean(t) for t in titles]
    titles = re.findall(r'"title"\s*:\s*\[?\s*"([^"]{10,300})"', raw)
    titles += re.findall(r"<title>([^<]{10,300})</title>", raw)
    return [_unescape_title(t) for t in titles]


def _clean(t):
    return re.sub(r"\s+", " ", _unescape_title(t)).strip()


def _doi(v):
    """Bare DOI (10.x/...) from a DOI or doi.org URL; None otherwise."""
    if not v:
        return None
    m = re.search(r"(10\.\d{4,9}/\S+)", str(v))
    return m.group(1) if m else None


def extract_records(raw, source):
    """
    WO-PACE 2026-12-03. One dict per candidate: title, doi, source_id.
    The titles are the same ones extract_titles() returns (checked in the
    selftest on fixtures); DOIs are read from the same record as the title.
      crossref  doi = DOI field; source_id = the DOI
      openalex  doi = doi field (URL form stripped); source_id = W id
      arxiv     doi = <arxiv:doi> when the entry has one; source_id = the
                arXiv abs id from <id>
    A record without a DOI gets None, rendered "--": not looked up
    elsewhere, not invented.
    """
    import json
    out = []
    if source == "arxiv":
        for block in re.findall(r"<entry\b.*?</entry>", raw, re.S):
            ts = re.findall(r"<title>([^<]{10,300})</title>", block)
            if not ts:
                continue
            idm = re.search(r"<id>\s*(?:https?://arxiv\.org/abs/)?([^<\s]+)"
                            r"\s*</id>", block)
            dm = re.search(r"<arxiv:doi[^>]*>([^<]+)</arxiv:doi>", block)
            for t in ts:
                out.append({"title": _clean(t),
                            "doi": _doi(dm.group(1)) if dm else None,
                            "source_id": ("arXiv:" + idm.group(1)) if idm
                            else None})
        return out
    try:
        data = json.loads(raw)
    except ValueError:
        return [{"title": t, "doi": None, "source_id": None}
                for t in extract_titles(raw, source)]
    if source == "crossref":
        items = (data.get("message") or {}).get("items") or []
        for it in items:
            t = it.get("title")
            t = t[0] if isinstance(t, list) and t else t
            if isinstance(t, str) and 10 <= len(t) <= 300 and '"' not in t:
                d = _doi(it.get("DOI"))
                out.append({"title": _unescape_title(t), "doi": d,
                            "source_id": d})
        return out
    items = data.get("results") or []
    for it in items:
        t = it.get("title")
        if isinstance(t, str) and 10 <= len(t) <= 300 and '"' not in t:
            wid = it.get("id")
            out.append({"title": _unescape_title(t), "doi": _doi(it.get("doi")),
                        "source_id": (wid.rsplit("/", 1)[-1] if wid
                                      else None)})
    return out


def cmd_run(argv):
    """The real run. Stage 1 has never executed from this machine."""
    entries = load_entries()
    watchable, unwatchable = split_watchable(entries)
    rows, nil = [], []
    live = "--live" in argv
    for e in watchable:
        q = build_query(e)
        for source in SOURCES:
            if not live:
                nil.append({"entry_id": e["entry_id"], "query": q,
                            "source": source + " (not queried: stage 1 not "
                            "run)"})
                continue
            try:
                raw = retrieve(q, source)
            except Exception as ex:                    # noqa: BLE001
                nil.append({"entry_id": e["entry_id"], "query": q,
                            "source": "%s (%s)" % (source,
                                                   describe_failure(ex))})
                continue
            recs = extract_records(raw, source)
            if not recs:
                nil.append({"entry_id": e["entry_id"], "query": q,
                            "source": source})
                continue
            for rec in recs:
                t_ = rec["title"]
                s2 = stage2(t_)
                rows.append({"entry_id": e["entry_id"], "query_string": q,
                             "candidate": t_, "doi": rec["doi"],
                             "source_id": rec["source_id"], "source": source,
                             "matches_would_measure":
                                 s2["matches_would_measure"],
                             "decided_by": s2["decided_by"],
                             "notes": "residue: %s" % (s2["residue"] or
                                                       s2["why"])})
    out_dir = (os.path.join(HERE, "samples") if "--dry" in argv
               else WATCH_DIR)
    stamp = "dry-run" if "--dry" in argv else None
    path = write_run(rows, unwatchable, nil, stamp=stamp, out_dir=out_dir)
    print(path)
    return 0


def main(argv):
    if "--selftest" in argv:
        return selftest()
    if "--null" in argv:
        null_test()
        return 0
    if "--verbalize" in argv:
        return cmd_verbalize()
    if "--entries" in argv:
        return cmd_entries()
    if "--run" in argv:
        return cmd_run(argv)
    print(__doc__.strip())
    print("\nusage: study_watch.py [--selftest | --null | --verbalize | "
          "--entries | --run [--live]]")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

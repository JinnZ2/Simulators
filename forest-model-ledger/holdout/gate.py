# SPDX-License-Identifier: CC0-1.0
"""gate.py: the only sanctioned way to read the holdout. It refuses until the Phase B freeze is complete.

Co-authored (JinnZ2 + Claude), 2026-12-16. Stdlib only. PROPOSED.

Before this file, holdout secrecy rested on Phase B "not reading" (HOLDOUT_A.md section 5). This gate
moves that into code: nothing here opens the source file until PHASE_B_FREEZE.md is complete.

Complete means all of:
  1 every required field in PHASE_B_FREEZE.md has a value (not empty, not VOID/TBD/TODO, not <...>)
  2 at least one FILE row, and every FILE row's sha256 matches that file in this folder now
  3 PHASE_B_FREEZE.md.ots exists beside it and covers sha256(PHASE_B_FREEZE.md): an OpenTimestamps
    proof made before access (JinnZ2 tools/sealed_build/ots.py stamp). This gate checks only that the
    proof covers the freeze file; checking its Bitcoin attestation is `ots verify`, outside stdlib.
Then the gate reads the source, checks its sha256 against HOLDOUT_A.md section 1, rebuilds the holdout
bytes exactly as section 5 states, and checks sha256(nonce || bytes) against holdout_commitment.json.
Any mismatch refuses.

    python3 holdout/gate.py status                 # COMPLETE, or each reason it is not; never reads data
    python3 holdout/gate.py open SOURCE.csv NONCE_HEX   # prints counts only; the call for code is open_holdout()

What it does not do: stop anyone from reading the public source directly. It makes the sanctioned path
refuse, and makes the freeze (with an outside date) a precondition that can be checked afterwards.
"""
import csv
import hashlib
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
LEDGER = os.path.dirname(HERE)
FREEZE = os.path.join(HERE, "PHASE_B_FREEZE.md")
COMMITMENT = os.path.join(HERE, "holdout_commitment.json")
SOURCE_SHA256 = "bb56ba5ac31b13be09cf3df42c1215b53255bb1eb3bb8a91838ab8cb4cb5c82c"  # HOLDOUT_A.md section 1
CUTOFF_YEAR = 2018  # HOLDOUT_A.md section 4: holdout = Year > 2018
REQUIRED = ("frozen_at_utc", "frozen_by", "branch_commit", "entry_point",
            "prediction_target", "scoring_rule", "threshold")
EMPTY = {"", "void", "tbd", "todo", "none", "null", "n/a", "na", "-", "?"}
OTS_MAGIC = b"\x00OpenTimestamps\x00\x00Proof\x00\xbf\x89\xe2\xe8\x84\xe8\x92\x94"


class Refused(Exception):
    pass


def ots_digest(path):
    """The file sha256 an OpenTimestamps proof covers (header only; version 1, sha256)."""
    data = open(path, "rb").read(len(OTS_MAGIC) + 2 + 32)
    if not data.startswith(OTS_MAGIC) or data[len(OTS_MAGIC)] != 1 or data[len(OTS_MAGIC) + 1] != 0x08:
        return None
    return data[len(OTS_MAGIC) + 2:len(OTS_MAGIC) + 34].hex()


def freeze_problems(freeze=FREEZE, base=LEDGER):
    """Every reason the freeze is not complete. Empty list = complete. Reads no holdout data."""
    if not os.path.exists(freeze):
        return [f"no freeze file: {os.path.relpath(freeze, base)}"]
    text = open(freeze, encoding="utf-8").read()
    out = []
    fields = dict(re.findall(r"^([a-z_]+):[ \t]*(.*?)[ \t]*$", text, re.M))
    for k in REQUIRED:
        v = fields.get(k, "")
        if v.strip().lower() in EMPTY or v.startswith("<"):
            out.append(f"field not filled: {k}")
    if not re.fullmatch(r"[0-9a-f]{40}", fields.get("branch_commit", "")):
        out.append("branch_commit is not a 40-hex git commit")
    rows = re.findall(r"^FILE[ \t]+(\S+)[ \t]+([0-9a-f]{64})[ \t]*$", text, re.M)
    if not rows:
        out.append("no FILE row: freeze at least the code that will be scored")
    for p, h in rows:
        full = os.path.normpath(os.path.join(base, p))
        if not full.startswith(os.path.abspath(base) + os.sep) or not os.path.isfile(full):
            out.append(f"FILE missing or outside the ledger: {p}")
        elif hashlib.sha256(open(full, "rb").read()).hexdigest() != h:
            out.append(f"FILE changed since freeze: {p}")
    proof = freeze + ".ots"
    if not os.path.exists(proof):
        out.append("no outside time anchor: PHASE_B_FREEZE.md.ots missing")
    elif ots_digest(proof) != hashlib.sha256(open(freeze, "rb").read()).hexdigest():
        out.append("PHASE_B_FREEZE.md.ots does not cover the freeze file as it is now")
    return out


def rebuild(source_bytes):
    """Header line, then every row with Year > CUTOFF_YEAR in source order, each ended by CRLF (section 5)."""
    lines = source_bytes.split(b"\r\n")
    if lines and lines[-1] == b"":
        lines.pop()
    header = next(csv.reader([lines[0].decode("utf-8")]))
    yi, ai = header.index("Year"), header.index("Author")
    keep, studies = [lines[0]], set()
    for line in lines[1:]:
        row = next(csv.reader([line.decode("utf-8")]))
        if int(row[yi]) > CUTOFF_YEAR:
            keep.append(line)
            studies.add(row[ai])
    return b"".join(l + b"\r\n" for l in keep), len(keep) - 1, len(studies)


def open_holdout(source_path, nonce_hex, freeze=FREEZE, base=LEDGER,
                 commitment=COMMITMENT, source_sha256=SOURCE_SHA256):
    """Return the holdout rows (list of dicts). Raises Refused before reading anything if the freeze is incomplete."""
    problems = freeze_problems(freeze, base)
    if problems:
        raise Refused("freeze incomplete: " + "; ".join(problems))
    nonce = bytes.fromhex(nonce_hex)
    if len(nonce) != 32:
        raise Refused("nonce must be 32 bytes")
    src = open(source_path, "rb").read()
    if hashlib.sha256(src).hexdigest() != source_sha256:
        raise Refused("source file is not the one fetched in Phase A (sha256 differs)")
    body, rows, studies = rebuild(src)
    c = json.load(open(commitment, encoding="utf-8"))
    if hashlib.sha256(nonce + body).hexdigest() != c["sha256_nonce_then_holdout_bytes"]:
        raise Refused("rebuilt holdout does not match the sealed commitment")
    if (rows, studies) != (c["row_count"], c["study_count"]):
        raise Refused(f"counts differ from the commitment: rows {rows}, studies {studies}")
    return list(csv.DictReader(io.StringIO(body.decode("utf-8"), newline="")))


def main(argv):
    if argv[1:] == ["status"]:
        problems = freeze_problems()
        print("COMPLETE" if not problems else "REFUSED\n" + "\n".join("  " + p for p in problems))
        return 0 if not problems else 1
    if len(argv) == 4 and argv[1] == "open":
        try:
            rows = open_holdout(argv[2], argv[3])
        except Refused as e:
            print(f"REFUSED  {e}")
            return 1
        print(f"OPENED  rows {len(rows)}  studies {len({r['Author'] for r in rows})}")
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))

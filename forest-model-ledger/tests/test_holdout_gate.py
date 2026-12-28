"""Holdout gate (holdout/gate.py): refuses until the Phase B freeze is complete. Stdlib only.

Synthetic data only: no test here reads the real source or the real holdout.

    python3 -m unittest tests.test_holdout_gate -v      # from forest-model-ledger/
"""
import hashlib, json, os, sys, tempfile, unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(HERE, "holdout"))
import gate as G

HEADER = b"N,Author,Year,rr"
ROWS = [b'1,"Smith, 2010",2010,0.1', b"2,Lee 2019,2019,0.2", b"3,Lee 2019,2019,0.3",
        b"4,Kim 2021,2021,0.4", b"5,Ruiz 2018,2018,0.5"]
NONCE = bytes(range(32))


def ots_for(path):
    return G.OTS_MAGIC + bytes([1, 0x08]) + hashlib.sha256(open(path, "rb").read()).digest() + b"\x00" + b"\x00" * 9


class Gate(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        d = self.base = self.tmp.name
        os.makedirs(os.path.join(d, "model"))
        self.code = os.path.join(d, "model", "score.py")
        open(self.code, "w").write("print('score')\n")
        self.source = os.path.join(d, "source.csv")
        open(self.source, "wb").write(b"\r\n".join([HEADER] + ROWS) + b"\r\n")
        body = HEADER + b"\r\n" + b"".join(r + b"\r\n" for r in ROWS[1:4])
        self.commitment = os.path.join(d, "holdout_commitment.json")
        json.dump({"study_count": 2, "row_count": 3,
                   "sha256_nonce_then_holdout_bytes": hashlib.sha256(NONCE + body).hexdigest()},
                  open(self.commitment, "w"))
        self.freeze = os.path.join(d, "PHASE_B_FREEZE.md")

    def tearDown(self):
        self.tmp.cleanup()

    def write_freeze(self, **over):
        f = dict(frozen_at_utc="2026-12-20T00:00:00Z", frozen_by="test", branch_commit="a" * 40,
                 entry_point="python3 model/score.py", prediction_target="rr per held-out study",
                 scoring_rule="mean abs error", threshold="0.2")
        f.update(over)
        sha = hashlib.sha256(open(self.code, "rb").read()).hexdigest()
        text = "".join(f"{k}: {v}\n" for k, v in f.items()) + f"FILE model/score.py {sha}\n"
        open(self.freeze, "w").write(text)
        open(self.freeze + ".ots", "wb").write(ots_for(self.freeze))

    def open(self, **kw):
        a = dict(freeze=self.freeze, base=self.base, commitment=self.commitment)
        a.update(kw)
        if "source_sha256" not in a:
            a["source_sha256"] = hashlib.sha256(open(self.source, "rb").read()).hexdigest()
        return G.open_holdout(self.source, NONCE.hex(), **a)

    def test_repo_template_refuses(self):
        problems = G.freeze_problems()
        self.assertTrue(any("field not filled" in p for p in problems))
        self.assertTrue(any(".ots missing" in p for p in problems))

    def test_no_freeze_refuses_without_reading_source(self):
        sha = hashlib.sha256(open(self.source, "rb").read()).hexdigest()
        os.remove(self.source)  # if the gate touched the source, this would raise FileNotFoundError, not Refused
        with self.assertRaises(G.Refused):
            self.open(source_sha256=sha)

    def test_void_field_refuses(self):
        self.write_freeze(threshold="VOID")
        with self.assertRaisesRegex(G.Refused, "threshold"):
            self.open()

    def test_changed_code_refuses(self):
        self.write_freeze()
        open(self.code, "a").write("# tuned after freezing\n")
        with self.assertRaisesRegex(G.Refused, "changed since freeze"):
            self.open()

    def test_missing_or_stale_proof_refuses(self):
        self.write_freeze()
        os.remove(self.freeze + ".ots")
        with self.assertRaisesRegex(G.Refused, "ots missing"):
            self.open()
        self.write_freeze()
        open(self.freeze, "a").write("note added after stamping\n")
        with self.assertRaisesRegex(G.Refused, "does not cover"):
            self.open()

    def test_file_outside_ledger_refuses(self):
        self.write_freeze()
        open(self.freeze, "a").write("FILE ../outside.py " + "0" * 64 + "\n")
        open(self.freeze + ".ots", "wb").write(ots_for(self.freeze))
        with self.assertRaisesRegex(G.Refused, "outside the ledger"):
            self.open()

    def test_complete_freeze_opens_and_matches_commitment(self):
        self.write_freeze()
        self.assertEqual(G.freeze_problems(self.freeze, self.base), [])
        rows = self.open()
        self.assertEqual([r["Year"] for r in rows], ["2019", "2019", "2021"])

    def test_wrong_source_nonce_or_commitment_refuses(self):
        self.write_freeze()
        with self.assertRaisesRegex(G.Refused, "not the one fetched"):
            self.open(source_sha256="0" * 64)
        with self.assertRaisesRegex(G.Refused, "does not match"):
            G.open_holdout(self.source, ("ff" * 32), freeze=self.freeze, base=self.base,
                           commitment=self.commitment,
                           source_sha256=hashlib.sha256(open(self.source, "rb").read()).hexdigest())


if __name__ == "__main__":
    unittest.main()

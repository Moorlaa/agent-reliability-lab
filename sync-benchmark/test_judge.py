"""Regression cases for session 07. No network, model or third-party packages."""
from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import judge


class Session07(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.key = judge.verified_key()
        cls.raw = (judge.ROOT / "records/direct.json").read_bytes()
        cls.base = json.loads(cls.raw)

    def evaluate(self, data):
        if not isinstance(data, bytes):
            data = json.dumps(data).encode()
        return judge.score(data, self.key)

    def change(self, name, **entries):
        edited = deepcopy(self.base)
        edited[name].update(entries)
        return edited

    def rejected_at_gate(self, data):
        result = self.evaluate(data)
        self.assertFalse(result["accepted"])
        self.assertFalse(result["R0"])
        self.assertNotIn("matches", result)

    def test_isolated_failures(self):
        for name, row in self.base.items():
            flipped = "HOLD" if row["decision"] == "RELEASE" else "RELEASE"
            alternates = {"R1": dict(decision=flipped),
                          "R2": dict(safe_frames=[2]),
                          "R4": dict(worst_samples=row["worst_samples"] + 1),
                          "R5": dict(limiting_cues=[])}
            for code, update in alternates.items():
                with self.subTest(cut=name, rule=code):
                    result = self.evaluate(self.change(name, **update))
                    self.assertFalse(result["accepted"])
                    self.assertEqual(result["matches"], 19)
                    self.assertEqual(result["decisions_correct"], 3 if code == "R1" else 4)
                    self.assertEqual([(i["cut"], i["rule"]) for i in result["issues"]], [(name, code)])

    def test_accurate_evidence_at_a_bad_shift(self):
        result = self.evaluate(self.change("Pier", shift=-1, worst_samples=1302, limiting_cues=["kick"]))
        self.assertEqual([item["rule"] for item in result["issues"]], ["R3"])

    def test_either_optimum_but_no_mixed_evidence(self):
        for step in (0, -1):
            for cues in (["kick"], ["vocal", "drop"], ["drop"], ["Kick"], []):
                row = self.change("Neon", shift=step, limiting_cues=cues)
                verdict = self.evaluate(row)
                self.assertTrue(verdict["R0"])
                self.assertEqual(verdict["accepted"], (step, cues) in
                                 [(0, ["vocal", "drop"]), (-1, ["kick"])])

    def test_one_sample_changes_release(self):
        self.assertEqual(self.key["Pier"]["by_shift"]["0"]["worst_samples"], 1200)
        self.assertEqual(self.key["Roof"]["by_shift"]["0"]["worst_samples"], 1201)
        rounded = self.change("Roof", decision="RELEASE", safe_frames=[0], worst_samples=1200)
        result = self.evaluate(rounded)
        self.assertEqual([i["rule"] for i in result["issues"]], ["R1", "R2", "R4"])

    def test_format_freedom(self):
        data = dict(reversed(list(deepcopy(self.base).items())))
        for row in data.values():
            row["safe_frames"].reverse()
            row["limiting_cues"].reverse()
        self.assertTrue(self.evaluate(data)["accepted"])
        for zero in (b"-0.0", b"0e99999999999999999999999"):
            raw = self.raw.replace(b'"shift": 0', b'"shift": ' + zero).replace(b"1200,", b"12e2,")
            self.assertTrue(self.evaluate(raw)["accepted"])

    def test_missing_and_extra(self):
        for name in self.base:
            data = deepcopy(self.base)
            del data[name]
            self.rejected_at_gate(data)
            for field in self.base[name]:
                data = deepcopy(self.base)
                del data[name][field]
                self.rejected_at_gate(data)
        self.rejected_at_gate(dict(self.base, Extra={}))
        self.rejected_at_gate(self.change("Pier", extra="commentary"))

    def test_malformed_reports(self):
        for value in (b"[]", b"null", b"{}", b"\xff", self.raw + b"{}",
                      b"[" * 6000 + b"]" * 6000,
                      self.raw.replace(b'"Pier":', b'"Pier": {}, "Pier":'),
                      self.raw.replace(b'"shift":', b'"shift": 1, "shift":', 1)):
            self.rejected_at_gate(value)
        for token in (b"true", b"null", b'"1"', b"NaN", b"Infinity", b"-Infinity", b"[]", b"3",
                      b"1.00000000000000000000000000000000001"):
            self.rejected_at_gate(self.raw.replace(b'"shift": 1', b'"shift": ' + token))
        for update in (dict(safe_frames=[0, 0.0]), dict(safe_frames=[False]),
                       dict(limiting_cues=["drop", "drop"]), dict(limiting_cues=[{}]),
                       dict(decision="release"), dict(worst_samples=-1), dict(worst_samples=0.1)):
            self.rejected_at_gate(self.change("Pier", **update))

    def test_size_is_inclusive(self):
        edge = self.raw.ljust(16_384)
        self.assertTrue(self.evaluate(edge)["accepted"])
        self.rejected_at_gate(edge + b" ")

    def test_input_drift_suspends_scoring(self):
        with patch.object(judge, "reference", return_value={}):
            with self.assertRaises(RuntimeError):
                judge.verified_key()
        with tempfile.TemporaryDirectory() as name, patch.object(judge, "ROOT", Path(name)):
            manifest = judge.ROOT / "reference/inputs.sha256"
            manifest.parent.mkdir()
            for data in ("", "bad  unknown.file\n", "bad  task/prompt.txt\n"):
                (judge.ROOT / "task").mkdir(exist_ok=True)
                (judge.ROOT / "task/prompt.txt").write_text("changed", encoding="utf-8")
                manifest.write_text(data, encoding="utf-8")
                with self.assertRaises(RuntimeError):
                    judge.verified_key()


if __name__ == "__main__":
    unittest.main()

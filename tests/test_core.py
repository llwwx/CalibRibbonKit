import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from calibribbonkit import analyze

ROOT = Path(__file__).resolve().parents[1] / "examples"
GOOD = json.loads((ROOT / "clean.json").read_text(encoding="utf-8"))
BAD = json.loads((ROOT / "flagged.json").read_text(encoding="utf-8"))


class AcceptanceTest(unittest.TestCase):
    def test_positive(self):
        self.assertTrue(analyze(GOOD, ROOT)["ok"])

    def test_negative(self):
        self.assertFalse(analyze(BAD, ROOT)["ok"])

    def test_deterministic(self):
        self.assertEqual(analyze(GOOD, ROOT), analyze(GOOD, ROOT))

    def test_cli_positive_negative(self):
        for name, code in [("clean", 0), ("flagged", 1)]:
            with self.subTest(name=name):
                p = subprocess.run(
                    [
                        sys.executable,
                        "-m",
                        "calibribbonkit",
                        str(ROOT / (name + ".json")),
                        "--json",
                    ],
                    capture_output=True,
                    text=True,
                )
                self.assertEqual(p.returncode, code, p.stderr)
                self.assertEqual(json.loads(p.stdout), analyze(GOOD if code == 0 else BAD, ROOT))

    def test_invalid_json(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "bad.json"
            p.write_text('{"x":1,"x":2}', encoding="utf-8")
            r = subprocess.run(
                [sys.executable, "-m", "calibribbonkit", str(p), "--json"],
                capture_output=True,
                text=True,
            )
            self.assertEqual(r.returncode, 2)
            self.assertIn("duplicate JSON key", r.stderr)

    def test_perfect(self):
        self.assertEqual(analyze(GOOD, ROOT)["summary"]["brier"], 0)

    def test_overconfident(self):
        self.assertEqual(analyze(BAD, ROOT)["summary"]["ece"], 1)

    def test_empty_retention(self):
        r = analyze({"records": [{"confidence": 0.2, "correct": False}], "thresholds": [1]}, ROOT)
        self.assertIsNone(r["details"]["selective_risk"][0]["risk"])

    def test_bin_boundaries(self):
        r = analyze(
            {
                "records": [
                    {"confidence": 0.0, "correct": False},
                    {"confidence": 0.5, "correct": True},
                    {"confidence": 1.0, "correct": True},
                ],
                "bins": 2,
            },
            ROOT,
        )
        self.assertEqual([b["count"] for b in r["details"]["bins"]], [1, 2])
        self.assertAlmostEqual(r["summary"]["ece"], 1 / 6)

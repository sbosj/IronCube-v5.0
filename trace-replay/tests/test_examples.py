# SPDX-License-Identifier: MIT
"""Black-box CLI and golden report checks. No network, no model downloads."""
import json
from pathlib import Path
import subprocess
import sys
import unittest

from replay import compare

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples"


class ExampleTests(unittest.TestCase):
    def test_reports(self):
        for name in ("cycle", "shift", "variable"):
            with self.subTest(trace=name):
                raw = subprocess.check_output([
                    sys.executable, "-B", str(ROOT / "replay.py"),
                    str(EXAMPLES / (name + ".json")), "--capacity", "2",
                ])
                expected = (EXAMPLES / (name + ".expected.json")).read_text(encoding="utf-8")
                self.assertEqual(json.loads(raw), json.loads(expected))

    def test_reject_invalid_command(self):
        proc = subprocess.run(
            [sys.executable, "-B", str(ROOT / "replay.py"),
             str(EXAMPLES / "cycle.json"), "--capacity", "0"],
            capture_output=True, check=False)
        self.assertEqual(proc.returncode, 2)
        self.assertEqual(proc.stdout, b"")

    def test_large_enough_cache(self):
        for name in ("cycle", "shift", "variable"):
            rows = json.loads((EXAMPLES / (name + ".json")).read_text())
            size = len({key for row in rows for key in row})
            report = compare(rows, size)
            for mode in ("off", "transition"):
                self.assertEqual(report[mode]["total_reads"], size)
                self.assertEqual(report[mode]["prefetch_reads"], 0)
                self.assertEqual(report[mode]["peak_blocks"], size)


if __name__ == "__main__":
    unittest.main()

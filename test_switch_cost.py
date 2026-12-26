import itertools
import subprocess
import sys
import unittest
from decimal import Decimal as D
from pathlib import Path
from switch_cost import pairings, savings, HIGH_USD, MEDIUM_USD


class Study(unittest.TestCase):
    def test_independent_exhaustive_oracle(self):
        # Enumerate actual boolean runs rather than restating the bounds.
        for n in range(1, 7):
            seen = {}
            for bits in itertools.product((0, 1), repeat=2*n):
                a, b = bits[:n], bits[n:]
                outcomes = list(zip(a, b))
                counts = tuple(outcomes.count(pair) for pair in [(1,0),(0,1),(1,1),(0,0)])
                seen.setdefault((sum(a), sum(b)), set()).add(counts)
            for (old, new), possibilities in seen.items():
                self.assertEqual(set(pairings(n, old, new)), possibilities)

    def test_all_feasible_overlaps(self):
        rows = list(pairings(225, 198, 195))
        self.assertEqual((len(rows), rows[0], rows[-1]), (28, (3,0,195,27), (30,27,168,0)))
        for loss, gain, _, _ in rows:
            self.assertEqual(savings(HIGH_USD, MEDIUM_USD, loss, gain, 5, 0), D("-3.6101"))

    def test_triage_changes_decision(self):
        for loss, net in [(3, "3.8899"), (10, "0.3899"), (11, "-0.1101"), (30, "-9.6101")]:
            self.assertEqual(savings(HIGH_USD, MEDIUM_USD, loss, loss-3, 2, D(".5")), D(net))

    def test_checked_in_table(self):
        root = Path(__file__).resolve().parent
        out = subprocess.check_output([sys.executable, "switch_cost.py", "--fix", "2",
                                       "--extra", "0.50", "--csv"], cwd=root, text=True)
        self.assertEqual(out, (root/"sensitivity.csv").read_text())

    def test_invalid(self):
        with self.assertRaises(ValueError):
            list(pairings(5, 6, 2))
        for args in (["--fix", "NaN"], ["--extra", "-1"], ["--runs", "2", "1", "3", "1", "0"]):
            p = subprocess.run([sys.executable, str(Path(__file__).with_name("switch_cost.py")), *args],
                               capture_output=True)
            self.assertEqual(p.returncode, 2)


if __name__ == "__main__":
    unittest.main()

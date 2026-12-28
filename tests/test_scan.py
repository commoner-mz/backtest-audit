import unittest
from backtestaudit import main, prefix_check, scan


class Checks(unittest.TestCase):
    def test_detection(self):
        hits = scan("x = p.diff(periods=-2)\ny = p.rolling(3, center=True).mean()\nz = x.fillna(method='bfill')")
        self.assertEqual([(h["rule"], h["line"]) for h in hits],
                         [("BT001", 1), ("BT002", 2), ("BT003", 3)])

    def test_clean(self):
        self.assertFalse(scan("s = price.shift(1).rolling(5).mean() # .bfill()"))

    def test_prefixes(self):
        prices = [10, 14, 9]
        self.assertFalse(prefix_check(lambda p: [0] + p[:-1], prices))
        self.assertEqual(prefix_check(lambda p: p[1:] + [0], prices)[0]["full"], 14)

    def test_short_output(self):
        with self.assertRaises(ValueError):
            prefix_check(lambda p: [], [1, 2])

    def test_ci(self):
        self.assertEqual(main(["examples/suspicious.py", "--fail-on-findings"]), 1)
        self.assertEqual(main(["examples/trailing.py", "--fail-on-findings"]), 0)

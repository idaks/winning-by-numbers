"""Quick unittest wrapper for fuzz_scc.py: a small fixed-seed
subset (40 graphs).  The full run is `python3 tests/fuzz_scc.py`."""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from fuzz_scc import run_fuzz  # noqa: E402


class TestSccAgainstEnumeration(unittest.TestCase):
    def test_fixed_seed_subset(self):
        s = run_fuzz(num_graphs=40, seed=1, verbose=False)
        self.assertGreater(s["queries"], 0)
        self.assertGreater(s["with_cycle"], 0)
        self.assertEqual(s["failures"], [])


if __name__ == "__main__":
    unittest.main()

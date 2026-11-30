"""Tests over every fixture in examples/.

For each fixture:
  - it loads;
  - if it has an `expected.values` block, each node's value and R match;
  - for each query node, P_pt/P_ac/P_ps/P_pr satisfy the inclusion hierarchy.
"""

import math
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, 'examples'))

from provenance import P_pt, P_ac, P_ps, P_pr, values  # noqa: E402
from loader import load_dir  # noqa: E402

EXAMPLES_DIR = os.path.join(ROOT, 'examples')


def _coerce_R(r):
    """Map YAML's `.inf` / 'inf' / numeric to a Python float for comparison."""
    if isinstance(r, str) and r.lower() in ('inf', '.inf', '+inf'):
        return math.inf
    return float(r)


class TestAllExamples(unittest.TestCase):
    """One sub-assertion per fixture; all fixtures share this test method."""

    def test_all_fixtures(self):
        examples = load_dir(EXAMPLES_DIR)
        self.assertGreater(len(examples), 0, 'no fixtures found')
        for ex in examples:
            with self.subTest(fixture=ex.name):
                # 1. Loader produced a non-empty graph.
                self.assertGreater(len(ex.graph), 0, f"{ex.name}: empty graph")

                # 2. values() runs without error on every fixture.
                info = values(ex.graph)
                self.assertEqual(set(info.keys()), set(ex.graph.keys()))

                # 3. If expected.values present, each node matches.
                exp = (ex.expected or {}).get('values')
                if exp:
                    for node, expected in exp.items():
                        self.assertIn(node, info, f"{ex.name}: missing {node}")
                        self.assertEqual(
                            info[node]['value'], expected['value'],
                            f"{ex.name}: value({node})",
                        )
                        self.assertEqual(
                            info[node]['R'], _coerce_R(expected['R']),
                            f"{ex.name}: R({node})",
                        )

                # 4. For each query, run P_* and check the inclusion hierarchy.
                for x in ex.queries:
                    e_pt = set(P_pt(ex.graph, x).edges)
                    e_ac = set(P_ac(ex.graph, x).edges)
                    e_ps = set(P_ps(ex.graph, x).edges)
                    e_pr = set(P_pr(ex.graph, x).edges)
                    self.assertTrue(
                        e_pr <= e_ps <= e_ac <= e_pt,
                        f"{ex.name} query={x}: inclusion broken",
                    )


if __name__ == '__main__':
    unittest.main()

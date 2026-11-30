"""Tests for provenance.py."""

import math
import os
import sys
import unittest

# Allow running from python/: `python3 -m unittest discover tests`
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from provenance import P_pt, P_ac, P_ps, P_pr, edge_label, to_dot, values


class TestTrivial(unittest.TestCase):
    """Smallest games: one terminal node, and one winning move."""

    def test_T1_single_node(self):
        g = {'a': set()}
        info = values(g)
        self.assertEqual(info['a']['value'], 'LOST')
        self.assertEqual(info['a']['R'], 0)
        self.assertEqual(info['a']['MM'], 1)
        for fn in (P_pt, P_ac, P_ps, P_pr):
            p = fn(g, 'a')
            self.assertEqual(set(p.nodes), {'a'})
            self.assertEqual(p.edges, {})

    def test_T2_two_nodes(self):
        g = {'a': {'b'}, 'b': set()}
        info = values(g)
        self.assertEqual(info['a']['value'], 'WON')
        self.assertEqual(info['a']['R'], 1)
        self.assertEqual(info['b']['value'], 'LOST')
        self.assertEqual(info['b']['R'], 0)
        for fn in (P_pt, P_ac, P_ps, P_pr):
            p = fn(g, 'a')
            self.assertEqual(set(p.nodes), {'a', 'b'})
            self.assertIn(('a', 'b'), p.edges)
            self.assertEqual(p.edges[('a', 'b')], 'W')


class TestRemoteness(unittest.TestCase):
    """Remoteness when a WON node is classified before its best successor."""

    def test_late_shortcut(self):
        # values() visits nodes in sorted order, so it classifies d (through c)
        # before it has classified the terminal zt.  By hand: a0, zt terminal
        # (R=0); b WON (R=1); c LOST (R=2); d WON through zt (R=1); e LOST (R=2).
        g = {'a0': set(), 'b': {'a0'}, 'c': {'b'}, 'd': {'c', 'zt'}, 'e': {'d'}, 'zt': set()}
        info = values(g)
        expected = {'a0': ('LOST', 0), 'zt': ('LOST', 0), 'b': ('WON', 1),
                    'c': ('LOST', 2), 'd': ('WON', 1), 'e': ('LOST', 2)}
        for node, (val, r) in expected.items():
            self.assertEqual(info[node]['value'], val, f"value({node})")
            self.assertEqual(info[node]['R'], r, f"R({node})")


class TestBlunder(unittest.TestCase):
    """A WON->WON edge is a blunder, removed in P_ac."""

    def test_won_to_won_is_blunder(self):
        # b, d terminal LOST; c is WON via d; a is WON via b.
        # a -> c is WON -> WON, a blunder.
        g = {'a': {'b', 'c'}, 'b': set(), 'c': {'d'}, 'd': set()}
        info = values(g)
        self.assertEqual(info['a']['value'], 'WON')
        self.assertEqual(info['c']['value'], 'WON')
        # In P_pt, a -> c is present and labeled 'B'
        pt = P_pt(g, 'a')
        self.assertIn(('a', 'c'), pt.edges)
        self.assertEqual(pt.edges[('a', 'c')], 'B')
        # In P_ac, a -> c is gone; a -> b is present and 'W'
        ac = P_ac(g, 'a')
        self.assertNotIn(('a', 'c'), ac.edges)
        self.assertIn(('a', 'b'), ac.edges)
        self.assertEqual(ac.edges[('a', 'b')], 'W')


class TestInclusionHierarchy(unittest.TestCase):
    """edges(P_pr) <= edges(P_ps) <= edges(P_ac) <= edges(P_pt)."""

    def assert_inclusion(self, g, x):
        e_pt = set(P_pt(g, x).edges)
        e_ac = set(P_ac(g, x).edges)
        e_ps = set(P_ps(g, x).edges)
        e_pr = set(P_pr(g, x).edges)
        self.assertTrue(e_pr <= e_ps, f"P_pr not subset of P_ps: extras = {e_pr - e_ps}")
        self.assertTrue(e_ps <= e_ac, f"P_ps not subset of P_ac: extras = {e_ps - e_ac}")
        self.assertTrue(e_ac <= e_pt, f"P_ac not subset of P_pt: extras = {e_ac - e_pt}")

    def test_chain(self):
        g = {'a': {'b'}, 'b': {'c'}, 'c': {'d'}, 'd': set()}
        self.assert_inclusion(g, 'a')

    def test_branching_won(self):
        g = {'a': {'b', 'c'}, 'b': set(), 'c': set()}
        self.assert_inclusion(g, 'a')

    def test_blunder_present(self):
        g = {'a': {'b', 'c'}, 'b': set(), 'c': {'d'}, 'd': set()}
        self.assert_inclusion(g, 'a')

    def test_counterexample_graph(self):
        # The cycle counterexample (examples/cycle-counterexample.yaml).
        g = _CYCLE_COUNTEREXAMPLE
        self.assert_inclusion(g, 'A')


class TestDeterminism(unittest.TestCase):
    """Two calls return identical results."""

    def test_ps_deterministic(self):
        g = {'a': {'b', 'c'}, 'b': set(), 'c': set()}
        p1 = P_ps(g, 'a')
        p2 = P_ps(g, 'a')
        self.assertEqual(p1.edges, p2.edges)
        self.assertEqual(p1.nodes.keys(), p2.nodes.keys())

    def test_pr_deterministic(self):
        g = _CYCLE_COUNTEREXAMPLE
        p1 = P_pr(g, 'A')
        p2 = P_pr(g, 'A')
        self.assertEqual(p1.edges, p2.edges)


class TestDraw(unittest.TestCase):
    """A 2-cycle is all DRAW."""

    def test_two_cycle(self):
        g = {'a': {'b'}, 'b': {'a'}}
        info = values(g)
        self.assertEqual(info['a']['value'], 'DRAW')
        self.assertEqual(info['b']['value'], 'DRAW')
        self.assertEqual(info['a']['R'], math.inf)
        self.assertEqual(info['a']['MM'], math.inf)
        for fn in (P_pt, P_ac, P_ps, P_pr):
            p = fn(g, 'a')
            self.assertEqual(set(p.nodes), {'a', 'b'})
            self.assertEqual(set(p.edges), {('a', 'b'), ('b', 'a')})
            for e in p.edges:
                self.assertEqual(p.edges[e], 'D')


class TestCycleCounterexample(unittest.TestCase):
    """The cycle counterexample (examples/cycle-counterexample.yaml).
    Demonstrates P_ps(x) is not always acyclic.
    """

    def setUp(self):
        self.g = _CYCLE_COUNTEREXAMPLE

    def test_values(self):
        info = values(self.g)
        # Values and remoteness, derived by hand:
        expected = {
            'H': ('LOST', 0), 'I': ('LOST', 0),
            'C': ('WON',  1), 'E': ('WON',  1),
            'F': ('LOST', 2), 'G': ('LOST', 2),
            'B': ('LOST', 2), 'D': ('LOST', 2),
            'A': ('WON',  3),
        }
        for node, (val, r) in expected.items():
            self.assertEqual(info[node]['value'], val, f"value({node})")
            self.assertEqual(info[node]['R'], r,     f"R({node})")

    def test_pt_full_graph(self):
        pt = P_pt(self.g, 'A')
        # All 9 nodes reachable from A; all 10 edges.
        self.assertEqual(set(pt.nodes), set('ABCDEFGHI'))
        self.assertEqual(len(pt.edges), 10)

    def test_ac_no_blunders(self):
        # All edges in this graph are non-blunder (no WON->WON edges).
        ac = P_ac(self.g, 'A')
        self.assertEqual(len(ac.edges), 10)

    def test_ps_contains_cycle(self):
        # Two winning strategies cover the cycle C->F->E->G->C between them:
        # one plays A->B, C->F, E->I, the other A->D, E->G, C->H.
        ps = P_ps(self.g, 'A')
        edges = set(ps.edges)
        cycle = {('C', 'F'), ('F', 'E'), ('E', 'G'), ('G', 'C')}
        missing = cycle - edges
        self.assertFalse(missing, f"P_ps(A) missing cycle edges: {missing}")
        self.assertTrue(set('ACFEG') <= set(ps.nodes))

    def test_pr_union_by_hand(self):
        # Def. 4.4, derived by hand: A (WON, R=3) keeps both countdown moves
        # A->B, A->D (R=2); the losing moves B->C, D->E stay; C and E (R=1)
        # keep only C->H, E->I (R=0) and drop C->F, E->G (R=2).
        self.assertEqual(set(P_pr(self.g, 'A').edges),
                         {('A', 'B'), ('A', 'D'), ('B', 'C'), ('D', 'E'), ('C', 'H'), ('E', 'I')})


class TestPrimaryByHand(unittest.TestCase):
    """P_pr = Def. 4.4 (union of optimal plays).  Expected sets derived by hand
    from the definition, not copied from the implementation."""

    def test_offramp_cycle(self):
        g = {'A': {'B', 'F'}, 'B': {'C'}, 'C': {'D', 'E'}, 'D': {'A'}, 'E': set(), 'F': set()}
        # A (WON, R=1): only A->F (R=0) is countdown; A->B (R=2) is dropped.
        self.assertEqual(set(P_pr(g, 'A').edges), {('A', 'F')})

    def test_klz13(self):
        g = {'a': {'b', 'c'}, 'c': {'d', 'e'}, 'd': {'f', 'g'}, 'e': {'d', 'h', 'm'},
             'g': {'d'}, 'k': {'l'}, 'l': {'e', 'm'}, 'm': {'e', 'n'}, 'n': {'m'}}
        # a (WON, R=1): a->b only.
        self.assertEqual(set(P_pr(g, 'a').edges), {('a', 'b')})
        # c (LOST, R=2): both losing moves; d keeps d->f (not d->g, R=2);
        # e keeps e->h (e->d and e->m are blunders, not in P_ac).
        self.assertEqual(set(P_pr(g, 'c').edges), {('c', 'd'), ('c', 'e'), ('d', 'f'), ('e', 'h')})


class TestEdgeLabels(unittest.TestCase):
    """W / L / D / B label assignment."""

    def test_labels_simple(self):
        g = {'a': {'b'}, 'b': set()}
        info = values(g)
        self.assertEqual(edge_label(info, 'a', 'b'), 'W')

    def test_labels_blunder(self):
        g = {'a': {'b', 'c'}, 'b': set(), 'c': {'d'}, 'd': set()}
        info = values(g)
        self.assertEqual(edge_label(info, 'a', 'c'), 'B')   # WON -> WON
        self.assertEqual(edge_label(info, 'a', 'b'), 'W')   # WON -> LOST
        self.assertEqual(edge_label(info, 'c', 'd'), 'W')   # WON -> LOST

    def test_labels_draw(self):
        g = {'a': {'b'}, 'b': {'a'}}
        info = values(g)
        self.assertEqual(edge_label(info, 'a', 'b'), 'D')


class TestDotRender(unittest.TestCase):
    """to_dot produces valid-looking output (smoke test only)."""

    def test_dot_contains_query_marker(self):
        g = {'a': {'b'}, 'b': set()}
        s = to_dot(P_ps(g, 'a'))
        self.assertIn('digraph', s)
        self.assertIn('penwidth=3', s)            # query-node highlight
        self.assertIn('label="a.1"', s)            # name.R label format
        self.assertIn('label="b.0"', s)
        self.assertNotIn('MM=', s)                 # MM is implicit, not shown


# ---- shared fixture ----

# The cycle counterexample (examples/cycle-counterexample.yaml).
# Edges: A->B, A->D, B->C, D->E, C->F, C->H, E->G, E->I, F->E, G->C.
_CYCLE_COUNTEREXAMPLE = {
    'A': {'B', 'D'},
    'B': {'C'},
    'C': {'F', 'H'},
    'D': {'E'},
    'E': {'G', 'I'},
    'F': {'E'},
    'G': {'C'},
    'H': set(),
    'I': set(),
}


if __name__ == '__main__':
    unittest.main()

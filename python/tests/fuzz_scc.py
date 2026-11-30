"""
Fuzz test: the SCC-based algorithm (positional_prov_scc.py, Fig. 8)
against witness enumeration (positional_prov_enumeration.py, Fig. 6).

The SCC-based algorithm needs P_ac(x) to have disjoint cycles (Def. 5.5).
The graphs here have disjoint cycles themselves, so P_ac(x) has them too.

Construction of one graph (n nodes, 4 <= n <= 20):
  - the nodes are split into blocks: disjoint cycles of length
    2..6 (no chords, no self-loops) and single nodes;
  - the blocks are put in a random order, and DAG edges run only from a
    node of an earlier block to a node of a later block, with a density
    chosen per graph;
  - the last block is always a single node with no out-edges (a terminal);
    some further single nodes are made terminals as well.

For every WON and LOST node q of every graph, the test compares
P_ps_scc(g, q) with P_ps_enumeration(g, q) on both the edge set
and the node set.  Witness enumeration is exponential; each call runs
under a timeout (Unix only), and a query whose enumeration times out is
counted as skipped, not as checked.

Usage (from python/):
    python3 tests/fuzz_scc.py [num_graphs] [seed]
Exits 1 on any mismatch or exception.
"""

from __future__ import annotations

import os
import random
import signal
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from provenance import Graph, values                     # noqa: E402
from positional_prov_enumeration import P_ps_enumeration           # noqa: E402
from positional_prov_scc import (P_ps_scc,   # noqa: E402
                                    _build_succ_pred, _compute_sccs)
from provenance import P_ac                              # noqa: E402

REF_TIMEOUT_S = 5


class _Timeout(Exception):
    pass


def _alarm(signum, frame):
    raise _Timeout()


def random_disjoint_cycle_graph(rng: random.Random, n: int) -> Graph:
    """A game graph on nodes 0..n-1 whose SCCs are disjoint simple
    cycles and single nodes, joined by DAG edges."""
    nodes = list(range(n))
    rng.shuffle(nodes)
    terminal = nodes.pop()          # reserved: last block, no out-edges
    cycle_share = rng.choice([0.3, 0.5, 0.7, 0.9])
    max_len = rng.choice([2, 3, 4, 6])

    blocks: list[list[int]] = []
    i = 0
    while i < len(nodes):
        rest = len(nodes) - i
        if rest >= 2 and rng.random() < cycle_share:
            k = rng.randint(2, min(max_len, rest))
            blocks.append(nodes[i:i + k])
            i += k
        else:
            blocks.append([nodes[i]])
            i += 1
    rng.shuffle(blocks)
    blocks.append([terminal])

    g: Graph = {u: set() for u in range(n)}
    for b in blocks:
        if len(b) >= 2:
            for j, u in enumerate(b):
                g[u].add(b[(j + 1) % len(b)])

    # Extra terminals: some single-node blocks get no out-edges at all.
    extra_term = rng.choice([0.0, 0.15, 0.3])
    terminals = {terminal}
    for b in blocks[:-1]:
        if len(b) == 1 and rng.random() < extra_term:
            terminals.add(b[0])

    density = rng.choice([0.08, 0.15, 0.25, 0.4])
    for bi, b in enumerate(blocks):
        later = [v for b2 in blocks[bi + 1:] for v in b2]
        for u in b:
            if u in terminals:
                continue
            for v in later:
                if rng.random() < density:
                    g[u].add(v)
            # A single node off the terminal set needs a move.
            if len(b) == 1 and not g[u]:
                g[u].add(rng.choice(later))
    return g


def graph_to_str(g: Graph) -> str:
    return "\n".join(f"  {u} -> {sorted(g[u])}" for u in sorted(g))


def run_fuzz(num_graphs: int = 400, seed: int = 20261128,
             verbose: bool = True) -> dict:
    """Returns counts and the list of failures (each a dict)."""
    rng = random.Random(seed)
    use_alarm = hasattr(signal, "SIGALRM")
    if use_alarm:
        old = signal.signal(signal.SIGALRM, _alarm)
    stats = {"graphs": 0, "queries": 0, "won": 0, "lost": 0,
             "skipped": 0, "with_cycle": 0, "failures": []}
    try:
        for trial in range(num_graphs):
            n = rng.randint(4, 20)
            g = random_disjoint_cycle_graph(rng, n)
            info = values(g)
            stats["graphs"] += 1
            for q in sorted(info):
                val = info[q]["value"]
                if val not in ("WON", "LOST"):
                    continue
                fail = None
                try:
                    alg = P_ps_scc(g, q)
                    if use_alarm:
                        signal.alarm(REF_TIMEOUT_S)
                    try:
                        ref = P_ps_enumeration(g, q)
                    finally:
                        if use_alarm:
                            signal.alarm(0)
                except _Timeout:
                    stats["skipped"] += 1
                    continue
                except Exception as e:                    # noqa: BLE001
                    fail = f"{type(e).__name__}: {e}"
                else:
                    if (alg.edge_set != ref.edge_set
                            or set(alg.nodes) != set(ref.nodes)):
                        fail = (
                            f"edges ref-alg {sorted(ref.edge_set - alg.edge_set)}, "
                            f"alg-ref {sorted(alg.edge_set - ref.edge_set)}; "
                            f"nodes ref-alg {sorted(set(ref.nodes) - set(alg.nodes))}, "
                            f"alg-ref {sorted(set(alg.nodes) - set(ref.nodes))}")
                stats["queries"] += 1
                stats["won" if val == "WON" else "lost"] += 1
                ac = P_ac(g, q)
                if any(len(c) > 1 for c in
                       _compute_sccs(ac, _build_succ_pred(ac)[0])):
                    stats["with_cycle"] += 1
                if fail:
                    stats["failures"].append(
                        {"trial": trial, "n": n, "query": q, "value": val,
                         "detail": fail, "graph": g})
                    if verbose:
                        print(f"MISMATCH trial {trial}, n={n}, query {q} "
                              f"({val}): {fail}\nGraph:\n{graph_to_str(g)}\n")
    finally:
        if use_alarm:
            signal.signal(signal.SIGALRM, old)
    return stats


def main() -> None:
    num_graphs = int(sys.argv[1]) if len(sys.argv) > 1 else 400
    seed = int(sys.argv[2]) if len(sys.argv) > 2 else 20261128
    s = run_fuzz(num_graphs, seed)
    print(f"Graphs: {s['graphs']} (seed {seed}, 4-20 nodes)")
    print(f"Queries checked: {s['queries']} "
          f"({s['won']} WON, {s['lost']} LOST); "
          f"skipped (enumeration timeout): {s['skipped']}")
    print(f"Queries whose P_ac contains a cycle: {s['with_cycle']}")
    print(f"Mismatches: {len(s['failures'])}")
    if s["failures"]:
        f = min(s["failures"], key=lambda f: (f["n"], len(f["graph"])))
        print(f"Smallest failing graph: trial {f['trial']}, n={f['n']}, "
              f"query {f['query']}\n{graph_to_str(f['graph'])}")
    sys.exit(1 if s["failures"] else 0)


if __name__ == "__main__":
    main()

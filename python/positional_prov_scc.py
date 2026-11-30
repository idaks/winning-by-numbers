"""
SCC-based algorithm for positional provenance (P_ps) when P_ac(x)
has disjoint cycles (the paper's Def. 5.5): every SCC of P_ac(x) is
a single node or a single cycle.  This is the paper's Fig. 8.

A witness follows a cycle only from a node where it enters the cycle (an
entry) to a node where it leaves it (an exit).  An in-cycle WON edge is
positional iff there exist an entry and an exit such that the exit lies
along the cycle after the edge and strictly before the entry (Lemma 5.16).
Given P_ac(x), the algorithm takes linear time (Thm. 5.18).

The algorithm is valid only for disjoint cycles.  It raises ValueError if
an SCC is neither a single node nor a single cycle.  The tests compare it
with witness enumeration (positional_prov_enumeration.py).
"""

from __future__ import annotations

from collections import defaultdict

from provenance import Graph, Node, Provenance, P_ac


def _build_succ_pred(ac: Provenance):
    """Build successor and predecessor adjacency lists."""
    succ: dict[Node, list[Node]] = defaultdict(list)
    pred: dict[Node, list[Node]] = defaultdict(list)
    for (u, v) in ac.edges:
        succ[u].append(v)
        pred[v].append(u)
    return succ, pred


def _compute_sccs(ac: Provenance, succ: dict[Node, list[Node]]) -> list[list[Node]]:
    """Tarjan's SCC algorithm.  Returns the SCCs (each a list of nodes) in
    reverse topological order: an SCC comes after every SCC reachable from it.
    Recursive, with depth up to the number of nodes."""
    index_counter = [0]
    stack: list[Node] = []
    on_stack: set[Node] = set()
    index: dict[Node, int] = {}
    lowlink: dict[Node, int] = {}
    sccs: list[list[Node]] = []

    def strongconnect(v: Node) -> None:
        index[v] = lowlink[v] = index_counter[0]
        index_counter[0] += 1
        stack.append(v)
        on_stack.add(v)

        for w in succ.get(v, []):
            if w not in index:
                strongconnect(w)
                lowlink[v] = min(lowlink[v], lowlink[w])
            elif w in on_stack:
                lowlink[v] = min(lowlink[v], index[w])

        if lowlink[v] == index[v]:
            scc = []
            while True:
                w = stack.pop()
                on_stack.discard(w)
                scc.append(w)
                if w == v:
                    break
            sccs.append(scc)

    for v in ac.nodes:
        if v not in index:
            strongconnect(v)

    return sccs


def _is_node_or_cycle(scc_nodes: set[Node], succ: dict[Node, list[Node]]) -> bool:
    """Check if an SCC is a single node or a single cycle: each node has
    exactly one successor (hence one predecessor) within the SCC."""
    if len(scc_nodes) <= 1:
        return True
    for u in scc_nodes:
        in_cycle_succs = [v for v in succ.get(u, []) if v in scc_nodes]
        if len(in_cycle_succs) != 1:
            return False
    return True


def _extract_cycle_order(
    scc_nodes: set[Node], succ: dict[Node, list[Node]]
) -> list[Node]:
    """Given an SCC that is a single cycle, return its nodes in cycle order,
    starting from an arbitrary node."""
    start = next(iter(scc_nodes))
    order = [start]
    cur = start
    while True:
        nxt = [v for v in succ[cur] if v in scc_nodes][0]
        if nxt == start:
            break
        order.append(nxt)
        cur = nxt
    return order


def _find_entry_points(
    scc_nodes: set[Node],
    pred: dict[Node, list[Node]],
    x: Node,
    reachable_in_witness: set[Node],
) -> set[Node]:
    """Return the entries of the cycle, the nodes where a witness of x can
    first meet it: the nodes with a predecessor outside the cycle that occurs
    in some witness, and x itself if it is on the cycle."""
    entries: set[Node] = set()

    for v in scc_nodes:
        for p in pred.get(v, []):
            if p not in scc_nodes and p in reachable_in_witness:
                entries.add(v)
                break

    if x in scc_nodes:
        entries.add(x)

    return entries


def _find_exits(
    scc_nodes: set[Node],
    succ: dict[Node, list[Node]],
    ac: Provenance,
) -> set[Node]:
    """Return the exits of the cycle: the WON nodes with a successor outside
    it.  A LOST node is never an exit, because a witness contains all its
    successors."""
    exits: set[Node] = set()
    for w in scc_nodes:
        if ac.nodes[w]['value'] != 'WON':
            continue
        if any(v not in scc_nodes for v in succ.get(w, [])):
            exits.add(w)
    return exits


def _positional_cycle_edges(
    cycle_order: list[Node],
    entries: set[Node],
    exits: set[Node],
    ac: Provenance,
) -> set[tuple[Node, Node]]:
    """Return the in-cycle WON edges that are positional (Lemma 5.16).

    The edge (u, v) from a WON node u is positional iff, following the cycle
    forward from v around to u, one meets an exit and, strictly later, an
    entry.  Two backward scans answer this for all edges in O(n) time, where
    n = len(cycle_order).  The scans run over the positions 0 .. 2n-1, where
    position p stands for the node cycle_order[p % n], so that a walk that
    starts at any position and goes once around the cycle does not wrap.
    """
    n = len(cycle_order)
    is_entry = [u in entries for u in cycle_order]
    is_exit = [u in exits for u in cycle_order]
    none = 2 * n                    # stands for "no such position"

    # next_entry[p]: the first entry position strictly after p
    next_entry = [none] * (2 * n)
    last_entry = none
    for p in range(2 * n - 1, -1, -1):
        next_entry[p] = last_entry
        if is_entry[p % n]:
            last_entry = p

    # entry_after_exit[p]: the least next_entry[q] over the exit positions
    # q >= p, that is, where the walk from p first has an exit behind it
    # and stands on an entry
    entry_after_exit = [none] * (2 * n)
    least = none
    for p in range(2 * n - 1, -1, -1):
        if is_exit[p % n]:
            least = min(least, next_entry[p])
        entry_after_exit[p] = least

    positional: set[tuple[Node, Node]] = set()
    for i, u in enumerate(cycle_order):
        if ac.nodes[u]['value'] != 'WON':
            continue
        # v is at position i + 1, and position i + n is u again
        if entry_after_exit[i + 1] <= i + n:
            positional.add((u, cycle_order[(i + 1) % n]))
    return positional


def P_ps_scc(g: Graph, x: Node) -> Provenance:
    """Compute positional provenance P_ps(x) when P_ac(x) has disjoint cycles,
    i.e. every SCC of P_ac(x) is a single node or a single cycle.

    Raises ValueError if an SCC is neither.
    """
    ac = P_ac(g, x)
    if ac.nodes[x]['value'] == 'DRAW':
        return Provenance(nodes=dict(ac.nodes), edges=dict(ac.edges), query=x)

    succ, pred = _build_succ_pred(ac)
    scc_node_sets = [set(scc) for scc in _compute_sccs(ac, succ)]
    for i, scc_nodes in enumerate(scc_node_sets):
        if not _is_node_or_cycle(scc_nodes, succ):
            raise ValueError(
                f"SCC {i} with nodes {scc_nodes} is neither a single node nor a single cycle. "
                "This algorithm only handles graphs with disjoint cycles."
            )

    reachable_in_witness: set[Node] = {x}             # nodes that occur in some witness of x
    non_positional: set[tuple[Node, Node]] = set()    # in-cycle WON edges in no witness

    # Process the SCCs in topological order, so that reachable_in_witness is
    # complete for the predecessors of an SCC when the SCC is processed.
    for scc_nodes in reversed(scc_node_sets):
        if len(scc_nodes) == 1:
            # A node on no cycle: if it occurs in a witness, then so does
            # each of its successors (Lemma 5.15).
            (node,) = scc_nodes
            if node in reachable_in_witness:
                reachable_in_witness.update(succ.get(node, []))
            continue

        cycle_order = _extract_cycle_order(scc_nodes, succ)
        exits = _find_exits(scc_nodes, succ, ac)
        entries = _find_entry_points(scc_nodes, pred, x, reachable_in_witness)
        positional = _positional_cycle_edges(cycle_order, entries, exits, ac)

        for i, u in enumerate(cycle_order):
            edge = (u, cycle_order[(i + 1) % len(cycle_order)])
            if ac.nodes[u]['value'] == 'WON' and edge not in positional:
                non_positional.add(edge)

        # The nodes of the cycle that occur in some witness are those
        # reachable from an entry along the remaining in-cycle edges.  Their
        # successors outside the cycle occur in some witness too (Lemma 5.15).
        seen: set[Node] = set()
        stack = list(entries)
        while stack:
            cur = stack.pop()
            if cur in seen:
                continue
            seen.add(cur)
            for v in succ.get(cur, []):
                if v not in scc_nodes:
                    reachable_in_witness.add(v)
                elif (cur, v) not in non_positional:
                    stack.append(v)
        reachable_in_witness |= seen

    # P_ps(x): the nodes that occur in some witness, and the edges of P_ac(x)
    # between them other than the non-positional ones.
    return Provenance(
        nodes={u: ac.nodes[u] for u in reachable_in_witness},
        edges={e: lbl for e, lbl in ac.edges.items()
               if e not in non_positional
               and e[0] in reachable_in_witness and e[1] in reachable_in_witness},
        query=x,
    )


# ---------- CLI ----------

if __name__ == '__main__':
    import sys
    from examples.loader import load_yaml

    if len(sys.argv) < 2:
        print(f'Usage: {sys.argv[0]} <fixture.yaml> [query_node]')
        sys.exit(1)

    ex = load_yaml(sys.argv[1])
    queries = [sys.argv[2]] if len(sys.argv) > 2 else ex.queries

    for q in queries:
        try:
            ps = P_ps_scc(ex.graph, q)
            print(f"P_ps({q}): nodes={sorted(ps.nodes)}, edges={sorted(ps.edges)}")
        except ValueError as e:
            print(f"P_ps({q}): {e}")

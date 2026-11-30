"""
Witness-enumeration algorithm for positional provenance (P_ps), the
paper's Fig. 6 (procedure Witnesses).

It enumerates all witnesses of x (Def. 5.3) recursively.  The set of nodes
on the current path detects cycles.  At a LOST node it combines the
witnesses of the successors and drops every combination in which some WON
node has two successors.  The union of all witnesses is P_ps(x) (Thm. 5.3),
so the algorithm computes P_ps(x) (Prop. 5.12).

The algorithm is correct on all game graphs and takes exponential time in
the worst case (Prop. 5.13).  The tests compare the SCC-based algorithm
with it.
"""

from __future__ import annotations

from collections import defaultdict
from provenance import Graph, Node, Provenance, P_ac


def _witnesses_rec(
    ac: Provenance,
    succ: dict[Node, list[Node]],
    visited: frozenset[Node],
    x: Node,
) -> list[set[tuple[Node, Node]]] | None:
    """Return the witnesses of x (as edge sets) that avoid the nodes in
    `visited`, the nodes on the path from the query to x.  Return None if
    there is none.

    Follows the procedure Witnesses of the paper's Fig. 6:
      - WON node: a witness takes one move to a LOST successor.
      - LOST node: a witness takes all moves, so every successor needs a
        witness.  Each choice of one witness per successor is combined, and
        a combination is kept only if every WON node in it has one successor.
    """
    val = ac.nodes[x]['value']

    if val == 'WON':
        # each witness of a successor y, with the move (x, y) added, is a
        # witness of x; a successor on the path would close a cycle
        results: list[set[tuple[Node, Node]]] = []
        for y in succ.get(x, []):
            if y in visited:
                continue
            sub = _witnesses_rec(ac, succ, visited | {x}, y)
            if sub is not None:
                for w in sub:
                    results.append(w | {(x, y)})
        return results if results else None

    else:  # LOST
        children = succ.get(x, [])
        if not children:
            # terminal: the witness with no edges
            return [set()]

        # every move belongs to the witness, so a successor on the path
        # closes a cycle
        for y in children:
            if y in visited:
                return None

        per_child: list[list[set[tuple[Node, Node]]]] = []
        for y in children:
            sub = _witnesses_rec(ac, succ, visited | {x}, y)
            if sub is None:
                return None
            per_child.append([w | {(x, y)} for w in sub])

        # combine: one witness per successor
        results = [set()]
        for child_witnesses in per_child:
            new_results = []
            for partial in results:
                for cw in child_witnesses:
                    new_results.append(partial | cw)
            results = new_results
        # consistency filter (last step of Witnesses in the paper): keep the
        # combinations in which every WON node has one successor
        kept = []
        for w in results:
            chosen = {}
            ok = True
            for (a, b) in w:
                if ac.nodes[a]['value'] == 'WON':
                    if chosen.setdefault(a, b) != b:
                        ok = False
                        break
            if ok:
                kept.append(w)
        results = kept
        return results if results else None


def enumerate_witnesses(ac: Provenance) -> list[set[tuple[Node, Node]]]:
    """Return all witnesses of the query x of ac = P_ac(x), as edge sets.
    x must be WON or LOST.

    A witness (Def. 5.3) is a subgraph of P_ac(x) that contains x, in which
    every WON node has exactly one successor, every LOST node has all its
    P_ac successors, and every play ends at a LOST terminal.
    """
    # successor lists in P_ac(x), sorted so that the enumeration order is fixed
    succ: dict[Node, list[Node]] = defaultdict(list)
    for (u, v) in ac.edges:
        succ[u].append(v)
    for u in succ:
        succ[u] = sorted(succ[u])

    witnesses = _witnesses_rec(ac, succ, frozenset(), ac.query)
    assert witnesses is not None     # a WON or LOST position has a witness (Prop. 5.2)
    return witnesses


def P_ps_enumeration(g: Graph, x: Node) -> Provenance:
    """Compute positional provenance P_ps(x) as the union of all witnesses of x."""
    ac = P_ac(g, x)
    if ac.nodes[x]['value'] == 'DRAW':
        return Provenance(nodes=dict(ac.nodes), edges=dict(ac.edges), query=x)

    all_edges: set[tuple[Node, Node]] = set()
    for w in enumerate_witnesses(ac):
        all_edges |= w
    nodes_ps = {x}
    for (u, v) in all_edges:
        nodes_ps.add(u)
        nodes_ps.add(v)

    return Provenance(
        nodes={u: ac.nodes[u] for u in nodes_ps},
        edges={e: ac.edges[e] for e in all_edges},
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

    from provenance import values, P_ps
    info = values(ex.graph)
    print('Values:')
    for n in sorted(info):
        print(f'  {n}: {info[n]}')

    for q in queries:
        print(f'\nP_ps_enumeration({q}):')
        ps_enum = P_ps_enumeration(ex.graph, q)
        print(f'  nodes: {sorted(ps_enum.nodes)}')
        print(f'  edges: {sorted(ps_enum.edges)}')

        print(f'P_ps, brute force ({q}):')
        ps_bf = P_ps(ex.graph, q)
        print(f'  nodes: {sorted(ps_bf.nodes)}')
        print(f'  edges: {sorted(ps_bf.edges)}')

        if ps_enum.edge_set == ps_bf.edge_set:
            print('  ✓ MATCH')
        else:
            print('  ✗ MISMATCH')
            print(f'    enumeration - brute force: {sorted(ps_enum.edge_set - ps_bf.edge_set)}')
            print(f'    brute force - enumeration: {sorted(ps_bf.edge_set - ps_enum.edge_set)}')

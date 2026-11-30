"""
Reference implementation of the provenance notions of the paper
"Winning by Numbers" (Bowers, Caminada, Ludaescher; IJAR): game values and
remoteness, and potential, actual, positional, and primary provenance.

The code follows the definitions directly and serves as the oracle for the
tests.  It is not optimized.
"""

from __future__ import annotations

import itertools
import math
from collections import defaultdict
from dataclasses import dataclass
from typing import Hashable, Mapping

# ---------- types ----------

Node = Hashable
Graph = dict[Node, set[Node]]            # adjacency: u -> {v : (u, v) in M}
Value = str                              # 'WON' | 'LOST' | 'DRAW'
EdgeLabel = str                          # 'W' | 'L' | 'D' | 'B' (B = blunder)


@dataclass
class Provenance:
    """Annotated subgraph: nodes carry (value, R, MM); edges carry W/L/D/B."""
    nodes: dict[Node, dict]                       # u -> {'value', 'R', 'MM'}
    edges: dict[tuple[Node, Node], EdgeLabel]     # (u, v) -> label
    query: Node

    @property
    def edge_set(self) -> set[tuple[Node, Node]]:
        return set(self.edges.keys())


# ---------- core: values ----------

def values(g: Graph) -> dict[Node, dict]:
    """Compute value, remoteness R, and min-max number MM = R + 1 of every node.

    Terminal (no out-edges): LOST, R = 0.
    WON: some successor is LOST;  R = 1 + min R over LOST successors.
    LOST: every successor is WON; R = 1 + max R over successors.
    Otherwise: DRAW, R = MM = inf.
    """
    nodes: list[Node] = sorted(set(g.keys()) | {v for vs in g.values() for v in vs})
    val: dict[Node, Value] = {}
    R: dict[Node, float] = {}

    # Pass 1: classify (WON / LOST / DRAW) by least fixed point.  The R values
    # written here can be too high, because a WON node may be classified
    # before its best LOST successor is known.
    changed = True
    while changed:
        changed = False
        for u in nodes:
            if u in val:
                continue
            succs = g.get(u, set())
            if not succs:
                val[u], R[u] = 'LOST', 0
                changed = True
                continue
            lost_succs = [s for s in succs if val.get(s) == 'LOST']
            if lost_succs:
                val[u] = 'WON'
                R[u] = 1 + min(R[s] for s in lost_succs)
                changed = True
                continue
            if all(val.get(s) == 'WON' for s in succs):
                val[u] = 'LOST'
                R[u] = 1 + max(R[s] for s in succs)
                changed = True
                continue

    for u in nodes:
        if u not in val:
            val[u], R[u] = 'DRAW', math.inf

    # Pass 2: lower R until nothing changes.
    changed = True
    while changed:
        changed = False
        for u in nodes:
            succs = g.get(u, set())
            if not succs:
                continue            # terminal LOST stays at R=0
            if val[u] == 'WON':
                lost_R = [R[s] for s in succs if val[s] == 'LOST']
                new_R = 1 + min(lost_R)
                if new_R < R[u]:
                    R[u] = new_R
                    changed = True
            elif val[u] == 'LOST':
                won_R = [R[s] for s in succs if val[s] == 'WON']
                new_R = 1 + max(won_R)
                if new_R < R[u]:
                    R[u] = new_R
                    changed = True
            # DRAW stays at inf

    return {
        u: {
            'value': val[u],
            'R': R[u],
            'MM': (R[u] + 1) if R[u] != math.inf else math.inf,
        }
        for u in nodes
    }


def edge_label(info: Mapping[Node, dict], u: Node, v: Node) -> EdgeLabel:
    """W/L/D for non-blunder edges; B for blunder edges.

    A move need not be optimal to be a non-blunder: every move that keeps
    the value counts.
      W: WON  -> LOST
      L: LOST -> WON
      D: DRAW -> DRAW
      B: any other move (a blunder; not in P_ac)
    """
    vu = info[u]['value']
    vv = info[v]['value']
    if vu == 'WON' and vv == 'LOST':
        return 'W'
    if vu == 'LOST' and vv == 'WON':
        return 'L'
    if vu == 'DRAW' and vv == 'DRAW':
        return 'D'
    return 'B'


# ---------- helpers ----------

def _reachable(adj: Mapping[Node, set[Node]], x: Node) -> set[Node]:
    seen: set[Node] = {x}
    stack = [x]
    while stack:
        u = stack.pop()
        for v in adj.get(u, ()):
            if v not in seen:
                seen.add(v)
                stack.append(v)
    return seen


def _restrict_to_reachable(
    edges: dict[tuple[Node, Node], EdgeLabel],
    x: Node,
) -> tuple[set[Node], dict[tuple[Node, Node], EdgeLabel]]:
    """Trim edges & node set to the forward closure of x in the edge subgraph."""
    adj: dict[Node, set[Node]] = defaultdict(set)
    for (u, v) in edges:
        adj[u].add(v)
    nodes = _reachable(adj, x)
    kept = {(u, v): lbl for (u, v), lbl in edges.items() if u in nodes and v in nodes}
    return nodes, kept


# ---------- P_pt ----------

def P_pt(g: Graph, x: Node) -> Provenance:
    """Potential provenance (paper, Def. 4.1): all nodes and moves reachable
    from x.
    """
    info = values(g)
    nodes_pt = _reachable(g, x)
    edges = {
        (u, v): edge_label(info, u, v)
        for u in nodes_pt
        for v in g.get(u, set())
    }
    return Provenance(
        nodes={u: info[u] for u in nodes_pt},
        edges=edges,
        query=x,
    )


# ---------- P_ac ----------

def P_ac(g: Graph, x: Node) -> Provenance:
    """Actual provenance (paper, Def. 4.3): the part of P_pt(x) reachable from
    x without blunders.
    """
    pt = P_pt(g, x)
    nb_edges = {(u, v): lbl for (u, v), lbl in pt.edges.items() if lbl != 'B'}
    nodes_ac, edges_ac = _restrict_to_reachable(nb_edges, x)
    return Provenance(
        nodes={u: pt.nodes[u] for u in nodes_ac},
        edges=edges_ac,
        query=x,
    )


# ---------- helpers for P_ps (strategy enumeration) ----------

def _strategy_play_graph(
    ac: Provenance,
    sigma: Mapping[Node, Node],
) -> dict[Node, set[Node]]:
    """Restrict ac to: at WON node u, only edge u -> sigma[u]; else keep all out-edges."""
    pg: dict[Node, set[Node]] = defaultdict(set)
    for (u, v) in ac.edges:
        if ac.nodes[u]['value'] == 'WON':
            if sigma.get(u) == v:
                pg[u].add(v)
        else:
            pg[u].add(v)
    return pg


def _has_cycle_reachable(pg: Mapping[Node, set[Node]], x: Node) -> bool:
    """True iff some path from x in pg revisits a node."""
    visited: set[Node] = set()
    in_progress: set[Node] = set()

    def visit(u: Node) -> bool:
        if u in in_progress:
            return True
        if u in visited:
            return False
        in_progress.add(u)
        for v in pg.get(u, set()):
            if visit(v):
                return True
        in_progress.remove(u)
        visited.add(u)
        return False

    return visit(x)


# ---------- P_ps ----------

def P_ps(g: Graph, x: Node) -> Provenance:
    """Positional provenance (paper, Def. 5.2), by brute force.

    A positional strategy sigma assigns each WON node u of P_ac(x) one LOST
    successor.  sigma is winning from x iff every play from x that follows
    sigma at WON nodes terminates, that is, iff no cycle is reachable from x
    once each WON node keeps only its move sigma(u).  P_ps(x) is the union,
    over all winning sigma, of the nodes and moves of these plays (Prop. 5.6).

    For a DRAW query, P_ps(x) = P_ac(x).  The enumeration is exponential in
    the number of WON nodes.
    """
    ac = P_ac(g, x)
    if ac.nodes[x]['value'] == 'DRAW':
        return Provenance(nodes=dict(ac.nodes), edges=dict(ac.edges), query=x)

    out_lost: dict[Node, list[Node]] = defaultdict(list)
    for (u, v) in ac.edges:
        if ac.nodes[u]['value'] == 'WON' and ac.nodes[v]['value'] == 'LOST':
            out_lost[u].append(v)
    won_list = sorted(u for u in ac.nodes if ac.nodes[u]['value'] == 'WON')
    choice_lists = [sorted(out_lost[u]) for u in won_list]

    nodes_ps: set[Node] = set()
    edges_ps: dict[tuple[Node, Node], EdgeLabel] = {}
    for combo in itertools.product(*choice_lists):
        sigma = dict(zip(won_list, combo))
        play_g = _strategy_play_graph(ac, sigma)
        if _has_cycle_reachable(play_g, x):
            continue                                  # not winning
        # Walk every (node, edge) reachable from x under this winning sigma.
        stack = [x]
        seen: set[Node] = {x}
        while stack:
            u = stack.pop()
            for v in play_g.get(u, set()):
                edges_ps[(u, v)] = ac.edges[(u, v)]
                if v not in seen:
                    seen.add(v)
                    stack.append(v)
        nodes_ps |= seen

    return Provenance(
        nodes={u: ac.nodes[u] for u in nodes_ps},
        edges=edges_ps,
        query=x,
    )


# ---------- P_pr ----------

def P_pr(g: Graph, x: Node) -> Provenance:
    """Primary provenance (paper, Def. 4.4; AF side Def. 6.2).

    The subgraph of P_ac(x) reachable from x once the non-countdown winning
    moves are removed: at a WON node u keep only the moves (u, v) with
    R(v) = R(u) - 1, and keep every losing move (LOST nodes) and every
    drawing move.  P_pr(x) is the union of all plays from x in which the
    winning player follows an optimal winning strategy (Prop. 4.3), and
    P_pr(x) = P_ac(x) for a DRAW query (Prop. 4.4).
    """
    ac = P_ac(g, x)
    kept = {
        (u, v): lbl for (u, v), lbl in ac.edges.items()
        if lbl != 'W' or ac.nodes[v]['R'] == ac.nodes[u]['R'] - 1
    }
    nodes_pr, edges_pr = _restrict_to_reachable(kept, x)
    return Provenance(
        nodes={u: ac.nodes[u] for u in nodes_pr},
        edges=edges_pr,
        query=x,
    )


# ---------- DOT rendering ----------

def to_dot(
    prov: Provenance, *,
    name: str = 'G',
    title: str | None = None,
    full_graph: Graph | None = None,
) -> str:
    """Emit Graphviz DOT for visualizing a Provenance subgraph.

    Conventions match the paper (cf. its Fig. 2b):
      - Rounded box nodes, pastel fill: WON=green, LOST=red, DRAW=yellow.
      - Node label is "name.R" (R replaced by ∞ for DRAW).
      - Edge color encodes the label: W=green, L=red, D=olive; blunder edges
        are gray, dashed.
      - The query node has a thicker border.
      - The top label is `title` (default: `name`).
      - Layout is left to right with decreasing R.  An edge with R(v) > R(u)
        is written as `v -> u [dir=back]`, which keeps the arrowhead on v.

    If `full_graph` is given, its nodes and edges that are not in `prov` are
    drawn too, in light gray.
    """
    fill_by_value = {'WON': '#A0FFA0', 'LOST': '#FFAAAA', 'DRAW': '#FFFFAA'}
    color_by_label = {'W': '#008000', 'L': '#CC0000', 'D': '#AAAA00'}
    EX_FILL, EX_BORDER, EX_FONT = '#F0F0F0', '#BBBBBB', '#999999'
    EX_EDGE = '#CCCCCC'

    def _r(x: float) -> str:
        return '∞' if x == math.inf else str(int(x))

    if full_graph is not None:
        info_full = values(full_graph)
        node_iter = list(info_full.keys())
        edge_iter = [(u, v) for u, vs in full_graph.items() for v in vs]
    else:
        info_full = prov.nodes
        node_iter = list(prov.nodes.keys())
        edge_iter = list(prov.edges.keys())

    title = title if title is not None else name
    lines = [
        f'digraph "{name}" {{',
        '  rankdir=LR;',
        f'  label="{title}"; labelloc="t"; fontname="palatino";',
        '  node [shape=box, style="rounded,filled", fontname="palatino"];',
    ]
    for u in node_iter:
        ni = info_full[u]
        included = u in prov.nodes
        thick = ', penwidth=3' if u == prov.query else ''
        if included:
            lines.append(
                f'  "{u}" [label="{u}.{_r(ni["R"])}", '
                f'fillcolor="{fill_by_value[ni["value"]]}"{thick}];'
            )
        else:
            lines.append(
                f'  "{u}" [label="{u}.{_r(ni["R"])}", '
                f'fillcolor="{EX_FILL}", color="{EX_BORDER}", '
                f'fontcolor="{EX_FONT}"{thick}];'
            )
    for (u, v) in edge_iter:
        in_prov = (u, v) in prov.edges
        if in_prov:
            lbl = prov.edges[(u, v)]
            if lbl == 'B':
                attrs = ['color="gray60"', 'style=dashed']
            else:
                attrs = [f'color="{color_by_label[lbl]}"']
        else:
            attrs = [f'color="{EX_EDGE}"', 'style=dotted']
        Ru = info_full[u]['R']
        Rv = info_full[v]['R']
        if Rv > Ru:
            attrs.append('dir=back')
            src, dst = v, u
        else:
            src, dst = u, v
        lines.append(f'  "{src}" -> "{dst}" [{", ".join(attrs)}];')
    lines.append('}')
    return '\n'.join(lines)

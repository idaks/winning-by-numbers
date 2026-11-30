"""The SCC-based algorithm of Fig. 8, transcribed line by line from the paper
and compared with brute force on random games whose actual provenance has
disjoint cycles (Def. 5.5).

The transcription is independent of ../positional_prov_scc.py, which
implements the same algorithm with linear-time scans.  The comments give the
line numbers of the algorithm as printed.
"""
import random, sys
from collections import defaultdict
from game_oracle import solve, val, aprov, brute_force_P_ps, rand_graph


def sccs(nodes, edges):
    """Strongly connected components (Tarjan, iterative), in reverse
    topological order: a component comes after every component it reaches."""
    succ = defaultdict(list)
    for (u, v) in edges: succ[u].append(v)
    idx, low, onstk, stk, out, counter = {}, {}, set(), [], [], [0]
    def strong(v):
        work = [(v, 0)]            # (node, index of its next successor to visit)
        while work:
            v, pi = work.pop()
            if pi == 0:
                idx[v] = low[v] = counter[0]; counter[0] += 1
                stk.append(v); onstk.add(v)
            recurse = False
            for i in range(pi, len(succ[v])):
                w = succ[v][i]
                if w not in idx:
                    work.append((v, i + 1)); work.append((w, 0)); recurse = True; break
                elif w in onstk:
                    low[v] = min(low[v], idx[w])
            if recurse: continue
            if low[v] == idx[v]:
                comp = []
                while True:
                    w = stk.pop(); onstk.discard(w); comp.append(w)
                    if w == v: break
                out.append(comp)
            if work:
                parent = work[-1][0]; low[parent] = min(low[parent], low[v])
    for v in nodes:
        if v not in idx: strong(v)
    return out


def has_disjoint_cycles(nodes, edges):
    """Def. 5.5: every component is a single node or a single cycle."""
    succ = defaultdict(list)
    for (u, v) in edges: succ[u].append(v)
    for comp in sccs(nodes, edges):
        if len(comp) == 1: continue
        cs = set(comp)
        if any(len([v for v in succ[u] if v in cs]) != 1 for u in comp):
            return False
    return True


def fig8(nodes, edges, R, x):
    """Fig. 8 for a won or lost query x whose actual provenance (nodes, edges)
    has disjoint cycles.  Returns (V_ps, E_ps)."""
    succ = defaultdict(list)
    for (u, v) in edges: succ[u].append(v)
    N, Reach = set(), {x}                                          # lines 3-4
    for comp in reversed(sccs(nodes, edges)):                      # lines 5-6
        VC = set(comp)
        EC = {(u, v) for (u, v) in edges if u in VC and v in VC}
        if len(comp) == 1:                                         # lines 7-9
            u = comp[0]
            if u in Reach: Reach |= set(succ[u])
            continue
        WC = {u for u in VC if val(R, u) == 'won'}                 # line 11
        Pin = {v for v in VC if any((u, v) in edges for u in Reach - VC)} \
              | ({x} & VC)                                         # line 12
        Pout = {u for u in WC if any(s not in VC for s in succ[u])}    # line 13
        nxt = {u: [v for v in succ[u] if v in VC][0] for u in VC}
        def reachable_without(v, p):
            """The nodes w with v ~> w in C minus p."""
            out, cur = set(), v
            while cur != p and cur not in out:
                out.add(cur); cur = nxt[cur]
            return out
        for (u, v) in EC:                                          # lines 14-16
            if u in WC and all(not (Pout & reachable_without(v, p)) for p in Pin):
                N.add((u, v))
        kept = defaultdict(list)
        for (a, b) in EC - N: kept[a].append(b)
        RC = set()                                                 # line 17
        for p in Pin:
            seen, stk = {p}, [p]
            while stk:
                a = stk.pop()
                for b in kept[a]:
                    if b not in seen: seen.add(b); stk.append(b)
            RC |= seen
        Reach |= RC | {w for v in RC for w in succ[v] if w not in VC}   # line 18
    Vps = Reach                                                    # line 19
    Eps = {(a, b) for (a, b) in edges - N if a in Vps and b in Vps}     # line 20
    return Vps, Eps


def agrees_with_brute_force(V, E, R, x, min_edges=0, max_edges=26):
    """Whether Fig. 8 returns the nodes and edges of the positional provenance
    found by brute force.  None if P_ac(x) does not have disjoint cycles or
    its number of edges is out of range."""
    nodes, edges = aprov(V, E, R, x)
    if (not min_edges <= len(edges) <= max_edges
            or not has_disjoint_cycles(nodes, edges)):
        return None
    ref_edges, _ = brute_force_P_ps(nodes, edges, R, x)
    ref_nodes = {p for e in ref_edges for p in e} | {x}
    return fig8(nodes, edges, R, x) == (ref_nodes, ref_edges)


if __name__ == "__main__":
    sys.setrecursionlimit(20000)

    # small dense games, query = first node
    rng = random.Random(1313); tested = bad = 0
    for _ in range(6000):
        k = rng.randint(4, 8)
        V = [f"n{i}" for i in range(k)]
        E = {u: sorted(w for w in V if w != u and rng.random() < 0.3) for u in V}
        R = solve(V, E)
        if val(R, V[0]) == 'drawn': continue
        ok = agrees_with_brute_force(V, E, R, V[0])
        if ok is None: continue
        tested += 1; bad += not ok
    print(f"small games:  {tested} instances with disjoint cycles, {bad} mismatches")

    # larger games of varying density, random query
    rng = random.Random(2718); tested = bad = 0
    while tested < 12000:
        V, E = rand_graph(rng.randint(5, 12), rng.uniform(0.18, 0.45), rng)
        R = solve(V, E)
        candidates = [v for v in V if val(R, v) != 'drawn' and E[v]]
        if not candidates: continue
        ok = agrees_with_brute_force(V, E, R, rng.choice(candidates), min_edges=4)
        if ok is None: continue
        tested += 1; bad += not ok
    print(f"larger games: {tested} instances with disjoint cycles, {bad} mismatches")

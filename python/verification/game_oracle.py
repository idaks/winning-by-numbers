"""Game-side oracle shared by the checks in this directory.

It is written independently of ../provenance.py, so that the two can be
compared.  A game is given as a list of nodes V and a dict E that maps each
node to the list of its successors.  Values are 'won', 'lost', and 'drawn'.
"""
import itertools
from collections import defaultdict

INF = float('inf')


def solve(V, E):
    """Remoteness R of every node (INF for drawn nodes), computed backwards
    from the terminals: round k/2 fixes the lost nodes of remoteness k and
    the won nodes of remoteness k + 1."""
    R = {v: INF for v in V}
    nsucc = {v: len(E[v]) for v in V}        # successors not yet known to be won
    pred = defaultdict(list)
    for u in V:
        for w in E[u]:
            pred[w].append(u)
    deleted = {v: False for v in V}          # value and remoteness are final
    T = [v for v in V if nsucc[v] == 0]      # lost nodes of remoteness k
    k = 0
    while T:
        Tnext = []
        for x in T:
            R[x] = k
            for y in pred[x]:                # y can move to the lost node x
                if deleted[y]:
                    continue
                R[y] = k + 1
                for z in pred[y]:
                    if deleted[z]:
                        continue
                    nsucc[z] -= 1
                    if nsucc[z] == 0:        # all successors of z are won
                        Tnext.append(z)
                deleted[y] = True
            deleted[x] = True
        T = [t for t in Tnext if not deleted[t]]
        k += 2
    return R


def val(R, v):
    """Value of v: drawn if R is infinite, won if R is odd, lost if R is even."""
    if R[v] == INF: return 'drawn'
    return 'won' if R[v] % 2 == 1 else 'lost'


def aprov(V, E, R, x):
    """Actual provenance of x as (nodes, edges): what x reaches without blunders."""
    def blunder(u, w):
        a, b = val(R, u), val(R, w)
        return not ((a == 'won' and b == 'lost') or (a == 'lost' and b == 'won')
                    or (a == 'drawn' and b == 'drawn'))
    nodes, edges = {x}, set()
    stack = [x]
    while stack:
        u = stack.pop()
        for w in E[u]:
            if blunder(u, w):
                continue
            edges.add((u, w))
            if w not in nodes:
                nodes.add(w); stack.append(w)
    return nodes, edges


def is_witness(nodes, edges, R, x, wedges):
    """Is the part of the edge set `wedges` reachable from x a witness of x
    (Def. 5.3)?  (nodes, edges) is the actual provenance of x."""
    s = defaultdict(list)
    for (u, v) in wedges:
        s[u].append(v)
    seen, stack = {x}, [x]
    while stack:
        u = stack.pop()
        for v in s[u]:
            if v not in seen:
                seen.add(v); stack.append(v)
    allsucc = defaultdict(list)
    for (u, v) in edges:
        allsucc[u].append(v)
    for u in seen:
        if val(R, u) == 'won':
            if len(s[u]) != 1: return False                 # (i)
        else:
            if set(s[u]) != set(allsucc[u]): return False   # (ii)
    # (iii): no cycle is reachable from x, and every node without a
    # successor is a terminal
    color = {}
    def acyclic_from(u):
        color[u] = 1
        for v in s[u]:
            if color.get(v) == 1: return False
            if color.get(v) is None and not acyclic_from(v): return False
        color[u] = 2
        return True
    if not acyclic_from(x): return False
    return all(s[u] or not allsucc[u] for u in seen)


def witnesses(nodes, edges, R, x):
    """All witnesses of x (Def. 5.3), as frozensets of edges, smallest first.
    Tries every choice of one successor per won node and keeps the choices
    whose induced subgraph is a witness.  Exponential."""
    succ = defaultdict(list)
    for (u, v) in edges:
        succ[u].append(v)
    wonnodes = [u for u in nodes if val(R, u) == 'won' and succ[u]]
    found = set()
    for choice in itertools.product(*[succ[u] for u in wonnodes]):
        pick = dict(zip(wonnodes, choice))
        wedges = {(u, v) for (u, v) in edges if val(R, u) != 'won' or pick[u] == v}
        s2 = defaultdict(list)
        for (u, v) in wedges: s2[u].append(v)
        seen, stack = {x}, [x]
        while stack:
            u = stack.pop()
            for v in s2[u]:
                if v not in seen: seen.add(v); stack.append(v)
        sub = frozenset((u, v) for (u, v) in wedges if u in seen)
        if is_witness(nodes, edges, R, x, sub):
            found.add(sub)
    return sorted(found, key=lambda w: (len(w), sorted(w)))


def brute_force_P_ps(nodes, edges, R, x):
    """Positional provenance of x by brute force: the union of the edges of
    all witnesses (Thm. 5.3).  Returns the union and the number of witnesses."""
    W = witnesses(nodes, edges, R, x)
    return set().union(*W), len(W)


def witness_size(w, R, x):
    """Size of a witness given as an edge set (Def. 5.7): its number of lost
    positions."""
    return len({u for e in w for u in e if val(R, u) == 'lost'}
               | ({x} if val(R, x) == 'lost' else set()))


def rand_graph(n, p, rng):
    """Random game on n nodes with edge probability p and at least one terminal."""
    V = [f"n{i}" for i in range(n)]
    E = {v: [] for v in V}
    for i in range(n):
        for j in range(n):
            if i != j and rng.random() < p:
                E[V[i]].append(V[j])
    E[V[rng.randrange(n)]] = []
    return V, E

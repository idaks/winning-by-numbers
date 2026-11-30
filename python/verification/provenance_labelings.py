"""The paragraph after Prop. 6.6 (Sect. 6.2), on random games: for a won or
lost position x, the labelings induced by P_ac(x), P_pr(x), and P_ps(x) are
strongly admissible labelings of the dual AF, and they label x.

The script also checks that restricting the game to the positions of a
provenance subgraph preserves the value of each of them.
"""
import os, random, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from provenance import P_ac, P_pr, values
from positional_prov_enumeration import P_ps_enumeration
from af_oracle import is_strongly_admissible
from game_oracle import solve, val

random.seed(861)
bad, n = {}, 0
for trial in range(3000):
    k = random.randint(4, 8)
    V = [f"n{i}" for i in range(k)]
    g = {u: set() for u in V}
    for u in V:
        for w in V:
            if u != w and random.random() < 0.3: g[u].add(w)
    x = V[0]
    if values(g)[x]['value'] == 'DRAW': continue
    attacks = [(v, u) for u in g for v in g[u]]      # the move u -> v is the attack v -> u
    for name, prov in [('P_ac', P_ac), ('P_pr', P_pr), ('P_ps', P_ps_enumeration)]:
        nodes = prov(g, x).nodes
        n += 1
        lab = {a: 'undec' for a in V}
        for u, d in nodes.items():
            lab[u] = 'out' if d['value'] == 'WON' else 'in'
        if lab[x] == 'undec' or not is_strongly_admissible(V, attacks, lab):
            bad.setdefault(name + ': labeling not strongly admissible', (g, x))
        restricted = {u: sorted(v for v in g[u] if v in nodes) for u in nodes}
        R = solve(list(nodes), restricted)
        if any(val(R, u).upper() != nodes[u]['value'] for u in nodes):
            bad.setdefault(name + ': a value changes in the restricted game', (g, x))
print(f"provenance subgraphs checked: {n}")
print("  failures:", "none" if not bad else "")
for k2, v in bad.items(): print(f"  {k2}: {str(v)[:120]}")

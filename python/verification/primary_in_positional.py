"""Prop. 5.19 (ii) on random games: P_pr(x) is a subgraph of P_ps(x).

The script also checks the reason: a countdown move of P_ac(x) is in
P_ps(x) whenever its source is.
"""
import os, random, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from provenance import P_ac, P_pr, values
from positional_prov_enumeration import P_ps_enumeration

random.seed(4242)
countdown_dropped = primary_outside = n = 0
for trial in range(4000):
    k = random.randint(4, 8)
    V = [f"n{i}" for i in range(k)]
    g = {u: set() for u in V}
    for u in V:
        for w in V:
            if u != w and random.random() < 0.3: g[u].add(w)
    x = V[0]
    if values(g)[x]['value'] == 'DRAW': continue
    ac, ps, pr = P_ac(g, x), P_ps_enumeration(g, x), P_pr(g, x)
    n += 1
    for (u, v), label in ac.edges.items():
        countdown = label == 'W' and ac.nodes[v]['R'] == ac.nodes[u]['R'] - 1
        countdown_dropped += countdown and u in ps.nodes and (u, v) not in ps.edges
    primary_outside += not (set(pr.edges) <= set(ps.edges) and set(pr.nodes) <= set(ps.nodes))
print(f"games checked: {n}")
print(f"  games where P_pr(x) is not a subgraph of P_ps(x)        : {primary_outside}")
print(f"  countdown moves missing from P_ps(x) although their source is in it: {countdown_dropped}")

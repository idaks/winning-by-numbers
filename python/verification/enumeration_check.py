"""../positional_prov_enumeration.py compared, on random games, with
game_oracle.brute_force_P_ps, which tries every positional strategy and
takes the union of those that give a witness."""
import os, random, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from positional_prov_enumeration import P_ps_enumeration
from game_oracle import solve, val, aprov, brute_force_P_ps

random.seed(20260803)
bad, n, skipped = [], 0, 0
for trial in range(4000):
    k = random.randint(4, 8)
    V = [f"n{i}" for i in range(k)]
    E = {v: set() for v in V}
    for u in V:
        for w in V:
            if u != w and random.random() < 0.28:
                E[u].add(w)
    g = {u: set(vs) for u, vs in E.items()}
    x = V[0]
    Elist = {u: sorted(vs) for u, vs in g.items()}
    R = solve(V, Elist)
    if val(R, x) == 'drawn':
        skipped += 1; continue
    nodes, edges = aprov(V, Elist, R, x)
    succ = {}
    for (a,b) in edges: succ.setdefault(a, []).append(b)
    won = [u for u in nodes if val(R,u)=='won' and succ.get(u)]
    prod = 1
    for u in won: prod *= len(succ[u])
    if prod > 20000:
        skipped += 1; continue
    ref_edges, _ = brute_force_P_ps(nodes, edges, R, x)
    try:
        got = P_ps_enumeration(g, x)
    except RecursionError:
        skipped += 1; continue
    n += 1
    if set(got.edges) != ref_edges:
        bad.append((Elist, x, sorted(set(got.edges) - ref_edges)[:3],
                    sorted(ref_edges - set(got.edges))[:3]))
print(f"games compared: {n} (skipped {skipped})")
print(f"P_ps_enumeration disagrees with the brute-force union: {len(bad)}")
for b in bad[:3]:
    print("  extra:", b[2], " missing:", b[3])
    print("  E =", b[0], " x =", b[1])

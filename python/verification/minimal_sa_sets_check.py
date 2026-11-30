"""Prop. 6.7 on random AFs: minimal strongly admissible sets and witnesses.

For an in argument x, a minimal set is a subset-minimal strongly admissible
set that contains x.  The in-set of a witness of x in the dual game
(Def. 5.3) is the set of its lost positions, that is, of its in arguments.

  C1  every minimal set is the in-set of some witness
  C2  every subset-minimal witness in-set is a minimal set
  C3  every witness in-set is strongly admissible
C1 and C2 together are Prop. 6.7 (ii) for subset-minimal sets.  A witness
in-set need not be subset-minimal (see the 'toy' AF in
provenance_examples.py), and the script counts the queries where the two
families differ.

Run:  python3 minimal_sa_sets_check.py [trials]
"""
import random
import sys

from game_oracle import solve, val, aprov, witnesses
from provenance_examples import dual_game, minimal_sa_sets, strongly_admissible

trials = int(sys.argv[1]) if len(sys.argv) > 1 else 3000
rng = random.Random(7)
bad = {'C1': 0, 'C2': 0, 'C3': 0}
queries = gap = 0
for _ in range(trials):
    n = rng.randint(3, 7)
    V = [chr(ord('a') + i) for i in range(n)]
    attacks = {(u, v) for u in V for v in V if u != v and rng.random() < 0.3}
    if not attacks:
        continue
    Vg, E = dual_game(sorted(attacks))
    R = solve(Vg, E)
    for x in Vg:
        if val(R, x) != 'lost':          # in-arguments only
            continue
        queries += 1
        nodes, A_edges = aprov(Vg, E, R, x)
        ins = {frozenset({u for e in w for u in e if val(R, u) == 'lost'} | {x})
               for w in witnesses(nodes, A_edges, R, x)}
        minimal_sets = {frozenset(S) for S in minimal_sa_sets(x, attacks, Vg)}
        minimal_ins = {S for S in ins if not any(T < S for T in ins)}
        bad['C1'] += not minimal_sets <= ins
        bad['C2'] += not minimal_ins <= minimal_sets
        bad['C3'] += not all(strongly_admissible(S, attacks) for S in ins)
        gap += ins != minimal_sets
print(f'{queries} in-argument queries; witness in-sets differ from the minimal sets in {gap}')
for k, v in bad.items():
    print(f'  {k}: {v} counterexamples')

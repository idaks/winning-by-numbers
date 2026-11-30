"""Strongly admissible explanations (Def. 6.3) on random AFs, by enumerating
all subgraphs of each AF.

  - Prop. 6.1: the labeling that a strongly admissible explanation of x
    induces on F is strongly admissible and labels x in or out.
  - Thm. 6.3: the subgraph-minimal strongly admissible explanations of x
    are exactly the AF witnesses of x (Def. 6.5).
"""
import random
from af_oracle import (grounded, subgraphs, minimal, is_strongly_admissible,
                       induced_labeling, is_sa_explanation, is_af_witness)

random.seed(2024)
bad, n, tested = {}, 0, 0
for trial in range(500):
    k = random.choice([4, 4, 5])
    A = [chr(ord('a') + i) for i in range(k)]
    pairs = [(u, v) for u in A for v in A if u != v]
    R = random.sample(pairs, random.randint(k - 1, min(len(pairs), 2 * k)))
    glab = grounded(A, R)
    n += 1
    for x in A:
        if glab[x] == 'undec':
            continue
        subs = [(set(a), set(r)) for a, r in subgraphs(A, R, x)]
        expl = [(a, r) for a, r in subs if is_sa_explanation(A, R, glab, x, a, r)]
        for (Ap, Rp) in expl:
            tested += 1
            lab = induced_labeling(A, Ap, glab)
            if not is_strongly_admissible(A, R, lab) or lab[x] == 'undec':
                bad.setdefault('Prop. 6.1', (R, x, sorted(Ap), sorted(Rp)))
        wits = [(a, r) for a, r in subs if is_af_witness(A, R, glab, x, a, r)]
        if sorted(map(str, minimal(expl))) != sorted(map(str, wits)):
            bad.setdefault('Thm. 6.3', (R, x))

print(f"AFs {n}; strongly admissible explanations {tested}")
for claim in ['Prop. 6.1', 'Thm. 6.3']:
    print(f"  {claim}: {'holds' if claim not in bad else 'FAILS ' + str(bad[claim])}")

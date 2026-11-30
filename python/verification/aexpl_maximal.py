"""The actual explanation E_ac(x) among the strongly admissible explanations
of x, on random AFs, by enumerating all subgraphs of each AF.

  - Prop. 6.2: E_ac(x) is a strongly admissible explanation of x, and
    every strongly admissible explanation of x is a subgraph of it.
  - The induced labelings are ordered as
    lab(E_ps(x)) <= lab(E_ac(x)) <= grounded labeling,
    where E_ps(x) is the union of the AF witnesses of x.  The script also
    counts how often each of the two inequalities is strict.
"""
import random
from af_oracle import grounded, subgraphs, aexpl, is_af_witness, is_sa_explanation


def lab_of(Ap, g):
    """The labeling induced by the arguments Ap, as (in set, out set)."""
    return (frozenset(a for a in Ap if g[a] == 'in'),
            frozenset(a for a in Ap if g[a] == 'out'))


def leq(l1, l2):
    return l1[0] <= l2[0] and l1[1] <= l2[1]


random.seed(1234)
bad, n, tot, below_grounded, above_ps = {}, 0, 0, 0, 0
for trial in range(400):
    k = random.choice([4, 4, 5])
    A = [chr(ord('a') + i) for i in range(k)]
    pairs = [(u, v) for u in A for v in A if u != v]
    R = random.sample(pairs, random.randint(k - 1, min(len(pairs), 2 * k)))
    g = grounded(A, R); n += 1
    for x in A:
        if g[x] == 'undec':
            continue
        tot += 1
        Aa, Ra = aexpl(A, R, g, x)
        subs = [(set(Ap), set(Rp)) for Ap, Rp in subgraphs(A, R, x)]
        if not is_sa_explanation(A, R, g, x, Aa, Ra):
            bad.setdefault('E_ac is an explanation', (R, x))
        for Ap, Rp in subs:
            if is_sa_explanation(A, R, g, x, Ap, Rp) and not (Ap <= Aa and Rp <= Ra):
                bad.setdefault('E_ac is maximal', (R, x, sorted(Ap), sorted(Rp)))
        wits = [Ap for Ap, Rp in subs if is_af_witness(A, R, g, x, Ap, Rp)]
        lab_ps, lab_a = lab_of(set().union(*wits), g), lab_of(Aa, g)
        lab_g = lab_of(A, g)
        if not (leq(lab_ps, lab_a) and leq(lab_a, lab_g)):
            bad.setdefault('order of the labelings', (R, x))
        below_grounded += lab_a != lab_g
        above_ps += lab_ps != lab_a

print(f"AFs {n}; queries {tot}")
for claim in ['E_ac is an explanation', 'E_ac is maximal', 'order of the labelings']:
    print(f"  {claim:24s}: {'holds' if claim not in bad else 'FAILS ' + str(bad[claim])[:90]}")
print(f"  lab(E_ac) strictly below the grounded labeling: {below_grounded}/{tot}")
print(f"  lab(E_ac) strictly above lab(E_ps)          : {above_ps}/{tot}")

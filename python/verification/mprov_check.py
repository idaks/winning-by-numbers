"""The primary explanation E_pr(x) (Def. 6.2) on random AFs, and where
Algorithm 2 of [CH24a] (see ch_check.py) sits relative to it.

A countdown witness is an AF witness in which every attack (u, v) from an in
argument on an out argument has MM(u) = MM(v) - 1.

  C1  the subgraph that Algorithm 2 follows is a subgraph of E_pr(x)
  C2  it is a countdown witness
  C3  E_pr(x) is the union of all countdown witnesses of x (Cor. 5.5)
  C4  E_pr(x) is acyclic (Remark 2)
"""
import random
from collections import defaultdict
from af_oracle import grounded, mm, is_af_witness, subgraphs, aexpl, acyclic
from ch_check import ch_alg2


def mexpl(A, R, glab, MM, x):
    """E_pr(x): E_ac(x) without the attacks (u, v) from an in argument with
    MM(u) != MM(v) - 1, restricted to what still reaches x."""
    _, Ra = aexpl(A, R, glab, x)
    keep = set()
    for (u, v) in Ra:
        if glab[u] == 'in' and glab[v] == 'out':          # IN attack
            if MM[u] == MM[v] - 1:
                keep.add((u, v))
        else:                                              # OUT attack
            keep.add((u, v))
    pred = defaultdict(list)
    for (u, v) in keep:
        pred[v].append(u)
    seen, stk = {x}, [x]
    while stk:
        c = stk.pop()
        for p in pred[c]:
            if p not in seen:
                seen.add(p)
                stk.append(p)
    return seen, {(u, v) for (u, v) in keep if u in seen and v in seen}


def is_countdown_witness(A, R, glab, MM, x, Ap, Rp):
    if not is_af_witness(A, R, glab, x, Ap, Rp):
        return False
    return all(MM[u] == MM[v] - 1
               for (u, v) in Rp if glab[u] == 'in' and glab[v] == 'out')


random.seed(23)
tally, ex, n = {}, {}, 0
for trial in range(500):
    k = random.choice([4, 5, 5])
    A = [chr(ord('a') + i) for i in range(k)]
    pairs = [(u, v) for u in A for v in A if u != v]
    R = random.sample(pairs, random.randint(k - 1, min(len(pairs), 2 * k)))
    glab = grounded(A, R)
    MM = mm(A, R, glab)
    n += 1
    for x in A:
        if glab[x] == 'undec':
            continue
        Ma, Mr = mexpl(A, R, glab, MM, x)
        if not acyclic(Ma, Mr):
            tally['C4-mexpl-cyclic'] = tally.get('C4-mexpl-cyclic', 0) + 1
            ex.setdefault('C4-mexpl-cyclic', (R, x, sorted(Mr)))

        wits = [(set(a), set(r)) for a, r in subgraphs(A, R, x)
                if is_af_witness(A, R, glab, x, a, r)]
        cwits = [(a, r) for a, r in wits
                 if is_countdown_witness(A, R, glab, MM, x, a, r)]
        # C3
        if cwits:
            uni = set().union(*[r for _, r in cwits])
            if uni != Mr:
                tally['C3-union-ne-mexpl'] = tally.get('C3-union-ne-mexpl', 0) + 1
                ex.setdefault('C3-union-ne-mexpl',
                              (R, x, sorted(Mr), sorted(uni)))
        if glab[x] == 'in':
            Ap, Rp = ch_alg2(A, R, glab, MM, x)
            if not (Rp <= Mr):                                     # C1
                tally['C1-alg2-outside-mexpl'] = \
                    tally.get('C1-alg2-outside-mexpl', 0) + 1
                ex.setdefault('C1-alg2-outside-mexpl',
                              (R, x, sorted(Rp - Mr)))
            if not is_countdown_witness(A, R, glab, MM, x, Ap, Rp):  # C2
                tally['C2-alg2-not-countdown-witness'] = \
                    tally.get('C2-alg2-not-countdown-witness', 0) + 1
                ex.setdefault('C2-alg2-not-countdown-witness',
                              (R, x, sorted(Rp)))

print(f"random AFs examined: {n}")
print("violations of C1 to C4:", tally if tally else "none")
for k2, v in ex.items():
    print(f"\n  {k2}: {v}")

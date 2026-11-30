"""Def. 6.5 (AF witness) and the minimality half of Thm. 6.3, on random
AFs, by enumerating all subgraphs of each AF.

  1. Def. 6.5 needs its reachability condition, that x is in W and every argument
     of W reaches x.  The other conditions alone admit subgraphs that are
     not strongly admissible explanations of x.
  2. No proper subgraph of an AF witness of x is a strongly admissible
     explanation of x.
"""
import random
from af_oracle import (grounded, subgraphs, aexpl, reaches, acyclic,
                       is_sa_explanation, _attackers)


def conditions_without_reachability(R, glab, Ap, Rp, Aa, Ra):
    """Def. 6.5 without its reachability condition: W is a subgraph of E_ac(x),
    every out argument has exactly one attack on it in W, every in argument
    has all attacks on it in W, and W is acyclic."""
    Rp = set(Rp)
    if not (set(Ap) <= Aa and Rp <= Ra):
        return False
    att = _attackers(R)
    for a in Ap:
        if glab[a] == 'out':
            if sum(1 for b in att[a] if (b, a) in Rp) != 1:
                return False
        elif not all((b, a) in Rp and b in Ap for b in att[a]):
            return False
    return acyclic(Ap, Rp)


random.seed(7)
unrooted, smaller, n = None, None, 0
for trial in range(400):
    k = random.choice([4, 4, 5])
    A = [chr(ord('a') + i) for i in range(k)]
    pairs = [(u, v) for u in A for v in A if u != v]
    R = random.sample(pairs, random.randint(k - 1, min(len(pairs), 2 * k)))
    glab = grounded(A, R); n += 1
    for x in A:
        if glab[x] == 'undec':
            continue
        Aa, Ra = aexpl(A, R, glab, x)
        subs = [(set(Ap), set(Rp)) for Ap, Rp in subgraphs(A, R, x)]
        cands = [(Ap, Rp) for Ap, Rp in subs
                 if conditions_without_reachability(R, glab, Ap, Rp, Aa, Ra)]
        expl = [(Ap, Rp) for Ap, Rp in subs
                if is_sa_explanation(A, R, glab, x, Ap, Rp)]
        for W in cands:
            if W not in expl and unrooted is None:
                unrooted = (R, x, sorted(W[0]), sorted(W[1]))
        for (Wa, Wr) in cands:
            if not reaches(Wa, Wr, x):
                continue                      # not an AF witness
            for (Ap, Rp) in expl:
                if Ap <= Wa and Rp <= Wr and (Ap, Rp) != (Wa, Wr) and smaller is None:
                    smaller = (R, x, sorted(Wa), sorted(Wr), sorted(Ap), sorted(Rp))
print(f"AFs {n}")
print("1. without the reachability condition, some subgraph is not an explanation:",
      f"yes, for example {unrooted}" if unrooted else "no")
print("2. some proper subgraph of an AF witness is an explanation:",
      f"YES (Thm. 6.3 FAILS): {smaller}" if smaller else "no")

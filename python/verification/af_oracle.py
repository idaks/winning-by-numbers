"""AF-side oracle shared by the checks in this directory: the grounded
labeling, min-max numbering, strongly admissible explanations (Def. 6.3),
AF witnesses (Def. 6.5), the actual explanation E_ac(x), and the
enumeration of all subgraphs of a small AF.

An AF is given as a list of arguments A and a collection R of attacks
(u, v), "u attacks v".  Labels are 'in', 'out', and 'undec'.
"""
import itertools
from collections import defaultdict


def _attackers(R):
    att = defaultdict(set)
    for (u, v) in R:
        att[v].add(u)
    return att


def grounded(A, R):
    """Grounded labeling, as a dict from arguments to labels."""
    lab = {a: None for a in A}
    att = _attackers(R)
    changed = True
    while changed:
        changed = False
        for a in A:
            if lab[a] is not None:
                continue
            if all(lab[b] == 'out' for b in att[a]):
                lab[a] = 'in'; changed = True
            elif any(lab[b] == 'in' for b in att[a]):
                lab[a] = 'out'; changed = True
    return {a: lab[a] or 'undec' for a in A}


def mm(A, R, lab):
    """Min-max numbering (Def. 2.5) of the in and out arguments of an
    admissible labeling of (A, R), with None for infinity.

    Numbers are assigned in increasing order k = 1, 2, ...  An in argument
    gets k when all its out attackers have numbers and 1 + their maximum is
    k.  An out argument gets k when some in attacker has number k - 1, and
    then no in attacker has a smaller number.
    """
    att = _attackers(R)
    num = {}
    labeled = [a for a in A if lab[a] != 'undec']
    for k in range(1, len(A) + 2):
        for a in labeled:
            if a in num:
                continue
            if lab[a] == 'in':
                outs = [b for b in att[a] if lab[b] == 'out']
                if (all(b in num for b in outs)
                        and 1 + max((num[b] for b in outs), default=0) == k):
                    num[a] = k
            elif any(lab[b] == 'in' and num.get(b) == k - 1 for b in att[a]):
                num[a] = k
    return {a: num.get(a) for a in labeled}


def is_admissible(A, R, lab):
    """Def. 2.2: every in argument has only out attackers, and every out
    argument has an in attacker."""
    att = _attackers(R)
    return all(all(lab[b] == 'out' for b in att[a]) if lab[a] == 'in'
               else any(lab[b] == 'in' for b in att[a]) if lab[a] == 'out'
               else True
               for a in A)


def is_strongly_admissible(A, R, lab):
    """Def. 2.6: admissible, and every in or out argument has a finite
    min-max number."""
    return (is_admissible(A, R, lab)
            and all(n is not None for n in mm(A, R, lab).values()))


def induced_labeling(A, Ap, glab):
    """The labeling of F that agrees with glab on Ap and is undec elsewhere."""
    return {a: (glab[a] if a in Ap else 'undec') for a in A}


def reaches(Ap, Rp, x):
    """Can every argument of Ap reach x via the attacks in Rp?"""
    pred = _attackers(Rp)
    seen, stk = {x}, [x]
    while stk:
        c = stk.pop()
        for p in pred[c]:
            if p not in seen:
                seen.add(p); stk.append(p)
    return seen == set(Ap)


def acyclic(Ap, Rp):
    succ = defaultdict(list)
    for (u, v) in Rp:
        succ[u].append(v)
    color = {}
    def dfs(u):
        color[u] = 1
        for v in succ[u]:
            if color.get(v) == 1: return False
            if v not in color and not dfs(v): return False
        color[u] = 2
        return True
    return all(dfs(u) for u in Ap if u not in color)


def is_sa_explanation(A, R, glab, x, Ap, Rp, well_founded=True):
    """Is F' = (Ap, Rp) a strongly admissible explanation of x (Def. 6.3)?
    glab is the grounded labeling of F = (A, R), and x is in or out.
    With well_founded=False, only clauses (i) to (iv) are tested."""
    att = _attackers(R)
    Rp = set(Rp)
    if glab[x] == 'undec':
        return False
    # (i) x is in F', and every argument of F' reaches x via attacks in F'
    if x not in Ap or not reaches(Ap, Rp, x):
        return False
    # (ii) every attack in F' is between an in and an out argument
    if not all({glab[u], glab[v]} == {'in', 'out'} for (u, v) in Rp):
        return False
    for a in Ap:
        if glab[a] == 'in':
            # (iii) every attack on an in argument is in F'
            if not all(b in Ap and (b, a) in Rp for b in att[a]):
                return False
        # (iv) an out argument has at least one in attacker in F'
        elif not any(glab[b] == 'in' and b in Ap and (b, a) in Rp for b in att[a]):
            return False
    if not well_founded:
        return True
    # (v) the min-max numbering of F', computed in F', is finite everywhere
    return all(n is not None
               for n in mm(Ap, Rp, {a: glab[a] for a in Ap}).values())


def is_af_witness(A, R, glab, x, Ap, Rp):
    """Is W = (Ap, Rp) an AF witness of x (Def. 6.5)?  W lies in E_ac(x)
    when its attacks are between in and out arguments and reach x."""
    att = _attackers(R)
    Rp = set(Rp)
    if x not in Ap or not reaches(Ap, Rp, x):
        return False
    if not all({glab[u], glab[v]} == {'in', 'out'} for (u, v) in Rp):
        return False
    for a in Ap:
        if glab[a] == 'out':
            # exactly one attack on a in W
            if sum(1 for b in att[a] if b in Ap and (b, a) in Rp) != 1:
                return False
        elif glab[a] == 'in':
            # all attacks on a are in W
            if not all(b in Ap and (b, a) in Rp for b in att[a]):
                return False
        else:
            return False
    return acyclic(Ap, Rp)


def aexpl(A, R, glab, x):
    """Actual explanation E_ac(x) (Def. 6.2) of an in or out argument x, as
    (arguments, attacks): the attacks between in and out arguments whose
    target reaches x along such attacks."""
    nb = [(u, v) for (u, v) in R if {glab[u], glab[v]} == {'in', 'out'}]
    pred = _attackers(nb)
    seen, stk = {x}, [x]
    while stk:
        c = stk.pop()
        for p in pred[c]:
            if p not in seen:
                seen.add(p); stk.append(p)
    return seen, {(u, v) for (u, v) in nb if v in seen}


def subgraphs(A, R, x):
    """All subgraphs (A', R') of (A, R) with x in A'.  Exponential."""
    others = [a for a in A if a != x]
    for k in range(len(others) + 1):
        for extra in itertools.combinations(others, k):
            Ap = set(extra) | {x}
            ind = [e for e in R if e[0] in Ap and e[1] in Ap]
            for m in range(len(ind) + 1):
                for Rp in itertools.combinations(ind, m):
                    yield Ap, set(Rp)


def minimal(cands):
    """The subgraph-minimal elements of a list of (A', R') pairs."""
    return [(Ap, Rp) for (Ap, Rp) in cands
            if not any(Aq <= Ap and Rq <= Rp and (Aq, Rq) != (Ap, Rp)
                       for (Aq, Rq) in cands)]

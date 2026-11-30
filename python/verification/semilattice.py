"""The join-semilattice remark in the paragraph after Prop. 6.6 (Sect. 6.2),
checked on random AFs: the labelings induced by nonempty unions of AF
witnesses of x form a join-semilattice.

  H1  the family is closed under join
  H2  its top element is the labeling induced by the union of all AF
      witnesses, that is, by E_ps(x)
  H3  every minimal element of the family is induced by a single AF witness
The script also counts the queries for which some AF witness induces a
labeling that is not minimal in the family.
"""
import random, itertools
from af_oracle import grounded, subgraphs, is_af_witness

def lab_of(Ap, g):
    return (frozenset(a for a in Ap if g[a] == 'in'),
            frozenset(a for a in Ap if g[a] == 'out'))

def leq(l1, l2):
    return l1[0] <= l2[0] and l1[1] <= l2[1]

random.seed(55)
bad, total, h4 = {}, 0, 0
for trial in range(300):
    k = random.choice([4, 5, 5])
    A = [chr(ord('a') + i) for i in range(k)]
    pairs = [(u, v) for u in A for v in A if u != v]
    R = random.sample(pairs, random.randint(k - 1, min(len(pairs), 2 * k)))
    g = grounded(A, R)
    for q in A:
        if g[q] == 'undec':
            continue
        ws = [(frozenset(Ap), frozenset(Rp)) for Ap, Rp in subgraphs(A, R, q)
              if is_af_witness(A, R, g, q, Ap, Rp)]
        if not ws:
            continue
        total += 1
        # the family: labelings of all nonempty unions of witnesses
        fam = {}
        for r in range(1, len(ws) + 1):
            for combo in itertools.combinations(ws, r):
                Au = frozenset().union(*[c[0] for c in combo])
                fam[lab_of(Au, g)] = Au
        wlabs = {lab_of(w[0], g) for w in ws}
        # H1 closure under join
        for l1, l2 in itertools.combinations(fam, 2):
            j = (l1[0] | l2[0], l1[1] | l2[1])
            if j not in fam:
                bad.setdefault('H1-not-closed', (R, q, l1, l2))
        # H2 top = lab of union of ALL witnesses
        topA = frozenset().union(*[w[0] for w in ws])
        top = lab_of(topA, g)
        if any(not leq(l, top) for l in fam):
            bad.setdefault('H2-no-top', (R, q))
        # H3 minimal elements come from single witnesses
        mins = [l for l in fam if not any(leq(m, l) and m != l for m in fam)]
        for m in mins:
            if m not in wlabs:
                bad.setdefault('H3-minimal-not-a-witness-labeling', (R, q, m))
        # some witness labeling is not minimal
        if any(w not in mins for w in wlabs):
            h4 += 1
print(f"queries with >=1 witness: {total}")
for h, text in [('H1-not-closed', 'H1 closed under join'),
                ('H2-no-top', 'H2 top element is lab(E_ps(x))'),
                ('H3-minimal-not-a-witness-labeling', 'H3 minimal elements come from witnesses')]:
    print(f"  {text:40s}: {'holds' if h not in bad else 'FAILS ' + str(bad[h])[:110]}")
print(f"  queries where some witness labeling is not minimal: {h4}/{total}")

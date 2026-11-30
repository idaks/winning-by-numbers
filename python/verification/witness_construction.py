"""The construction in the proof of Thm. 6.3 that finds an AF witness inside
any strongly admissible explanation F' of x, on random AFs.

Starting from x, W takes every attack of F' on an in argument and, at an out
argument, one countdown attack: an attack from an in argument whose min-max
number in F' is one less.  The script checks that such an attack always
exists, that W is an AF witness of x inside F', and that W = F' when F' is
subgraph-minimal.
"""
import random
from collections import defaultdict
from af_oracle import grounded, mm, subgraphs, is_af_witness, is_sa_explanation


def build_W(glab, x, Ap, Rp):
    """The subgraph W of F' = (Ap, Rp), or None if some out argument has no
    countdown attack in F'."""
    MMp = mm(Ap, Rp, {a: glab[a] for a in Ap})
    att_in_Fp = defaultdict(list)
    for (u, v) in Rp:
        att_in_Fp[v].append(u)
    Wa, Wr, stack = {x}, set(), [x]
    while stack:
        z = stack.pop()
        if glab[z] == 'in':                     # every attack on it
            for u in att_in_Fp[z]:
                Wr.add((u, z))
                if u not in Wa:
                    Wa.add(u); stack.append(u)
        else:                                   # one countdown attack
            cands = [u for u in att_in_Fp[z]
                     if glab[u] == 'in' and MMp[u] == MMp[z] - 1]
            if not cands:
                return None                     # construction fails
            u = sorted(cands)[0]
            Wr.add((u, z))
            if u not in Wa:
                Wa.add(u); stack.append(u)
    return Wa, Wr


random.seed(2718)
bad, n, tested = {}, 0, 0
for trial in range(400):
    k = random.choice([4, 4, 5])
    A = [chr(ord('a') + i) for i in range(k)]
    pairs = [(u, v) for u in A for v in A if u != v]
    R = random.sample(pairs, random.randint(k - 1, min(len(pairs), 2 * k)))
    glab = grounded(A, R); n += 1
    for x in A:
        if glab[x] == 'undec':
            continue
        expl = [(set(Ap), set(Rp)) for Ap, Rp in subgraphs(A, R, x)
                if is_sa_explanation(A, R, glab, x, Ap, Rp)]
        for Ap, Rp in expl:
            tested += 1
            out = build_W(glab, x, Ap, Rp)
            if out is None:
                bad.setdefault('no-countdown-attacker', (R, x, sorted(Ap), sorted(Rp)))
                continue
            Wa, Wr = out
            if not (Wa <= Ap and Wr <= Rp):
                bad.setdefault('W-not-inside-Fprime', (R, x))
            if not is_af_witness(A, R, glab, x, Wa, Wr):
                bad.setdefault('W-not-a-witness', (R, x, sorted(Wa), sorted(Wr)))
            is_minimal = not any(Aq <= Ap and Rq <= Rp and (Aq, Rq) != (Ap, Rp)
                                 for Aq, Rq in expl)
            if is_minimal and (Wa, Wr) != (Ap, Rp):
                bad.setdefault('minimal-but-W-differs', (R, x, sorted(Ap), sorted(Rp)))

print(f"AFs {n}; strongly admissible explanations {tested}")
for claim, text in [('no-countdown-attacker', 'every out argument has a countdown attack'),
                    ('W-not-inside-Fprime', "W is a subgraph of F'"),
                    ('W-not-a-witness', 'W is an AF witness of x'),
                    ('minimal-but-W-differs', "W = F' when F' is minimal")]:
    print(f"  {text:42s}: {'holds' if claim not in bad else 'FAILS ' + str(bad[claim])[:110]}")

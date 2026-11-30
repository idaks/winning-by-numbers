"""Algorithm 2 of Caminada and Harikrishnan, "Tractable Algorithms for Strong
Admissibility" (the paper's [CH24a]), compared with Def. 6.3 on random AFs.

Algorithm 2 prunes a strongly admissible labeling top-down from an in
argument x.  It labels every attacker of an in argument out and, for each
out argument, keeps one in attacker of minimal min-max number.  Here its
input is the grounded labeling.

  1. The subgraph that Algorithm 2 follows is a strongly admissible
     explanation of x (Def. 6.3) and an AF witness of x (Def. 6.5).
  2. Def. 6.3 is more general: some subgraph-minimal strongly admissible
     explanations defend an out argument by an attacker that is not of
     minimal number.  The script counts them.
  3. Clause (v) of Def. 6.3 is needed: on the AF A->B->C->D->E->B with
     query E, the cycle through B, C, D, E satisfies clauses (i) to (iv).
"""
import random
from collections import defaultdict
from af_oracle import grounded, mm, is_sa_explanation, is_af_witness, subgraphs, minimal


def ch_alg2(A, R, glab, MM, x):
    """Algorithm 2 on the labeling glab with numbering MM and the in argument
    x.  The algorithm returns a labeling.  This function returns the subgraph
    (A', R') it follows: every attack on an argument it labels in and, for
    each argument Y it labels out, the attack from the in attacker of Y that
    line 18 finds already labeled in, or that line 19 chooses."""
    attackers = defaultdict(set)
    for (u, v) in R:
        attackers[v].add(u)
    Ap, Rp, queue = {x}, set(), [x]
    defended = set()                           # out arguments that have their in attacker
    while queue:
        X = queue.pop(0)                       # lines 13-14
        for Y in sorted(attackers[X]):         # lines 15-17: Y becomes out
            Rp.add((Y, X))
            Ap.add(Y)
            if Y in defended:
                continue
            defended.add(Y)
            ins = [z for z in sorted(attackers[Y]) if glab[z] == 'in']
            lowest = [z for z in ins if MM[z] == min(MM[z] for z in ins)]
            labeled_in = [z for z in lowest if z in Ap]
            if labeled_in:                     # line 18
                Z = labeled_in[0]
            else:                              # lines 19-21
                Z = lowest[0]
                Ap.add(Z)
                queue.append(Z)
            Rp.add((Z, Y))
    return Ap, Rp


def countdown_ok(A, R, glab, MM, Ap, Rp):
    """Does every out argument of F' have a countdown attack in F', that is,
    an attack from an in argument whose min-max number is one less?"""
    for v in Ap:
        if glab[v] == 'out':
            if not any(glab[u] == 'in' and (u, v) in Rp and MM[u] == MM[v] - 1
                       for u in A):
                return False
    return True


def check(A, R):
    glab = grounded(A, R)
    MM = mm(A, R, glab)
    out = []
    for x in A:
        if glab[x] != 'in':
            continue                      # Algorithm 2 takes an in argument
        # claim 1
        Ap, Rp = ch_alg2(A, R, glab, MM, x)
        if not is_sa_explanation(A, R, glab, x, Ap, Rp):
            out.append(('alg2-fails-def-6.3', x, sorted(Ap), sorted(Rp)))
        if not is_af_witness(A, R, glab, x, Ap, Rp):
            out.append(('alg2-not-a-witness', x, sorted(Ap), sorted(Rp)))
    for x in A:
        if glab[x] == 'undec':
            continue
        # claim 2
        expl = [(set(a), set(r)) for a, r in subgraphs(A, R, x)
                if is_sa_explanation(A, R, glab, x, a, r)]
        for (Ap, Rp) in minimal(expl):
            if not countdown_ok(A, R, glab, MM, Ap, Rp):
                out.append(('minimal-uses-noncountdown', x, sorted(Ap), sorted(Rp)))
    return out


if __name__ == "__main__":
    random.seed(5)
    tally, ex, n = {}, {}, 0
    for trial in range(400):
        k = random.choice([4, 4, 5])
        A = [chr(ord('a') + i) for i in range(k)]
        pairs = [(u, v) for u in A for v in A if u != v]
        R = random.sample(pairs, random.randint(k - 1, min(len(pairs), 2 * k)))
        n += 1
        for f in check(A, R):
            tally[f[0]] = tally.get(f[0], 0) + 1
            ex.setdefault(f[0], (A, R, f))

    print(f"random AFs examined: {n}")
    for key, text in [('alg2-fails-def-6.3', '1. outputs of Algorithm 2 that violate Def. 6.3'),
                      ('alg2-not-a-witness', '1. outputs of Algorithm 2 that are not AF witnesses'),
                      ('minimal-uses-noncountdown',
                       '2. minimal explanations with an attacker not of minimal number')]:
        print(f"  {text}: {tally.get(key, 0)}")
    for key, (A, R, f) in ex.items():
        print(f"  example for {key}: R={R} x={f[1]} A'={f[2]} R'={f[3]}")

    A = list("ABCDE")
    R = [('A', 'B'), ('B', 'C'), ('C', 'D'), ('D', 'E'), ('E', 'B')]
    glab = grounded(A, R)
    MM = mm(A, R, glab)
    cycle = ({'B', 'C', 'D', 'E'}, {('E', 'B'), ('B', 'C'), ('C', 'D'), ('D', 'E')})
    print("3. AF A->B->C->D->E->B, query E, cycle through B, C, D, E:")
    print("  satisfies clauses (i) to (iv):",
          is_sa_explanation(A, R, glab, 'E', *cycle, well_founded=False))
    print("  satisfies Def. 6.3:", is_sa_explanation(A, R, glab, 'E', *cycle))
    print("  Algorithm 2 follows:", tuple(sorted(s) for s in ch_alg2(A, R, glab, MM, 'E')))

"""Check Example 2 of the paper (the running example of Section 2).

The example is built on the AF of Fig. 1a (the framework of Example 1),
with query argument A:

        attacks  B->A  C->A  D->A  E->B  F->C  F->D
                 G->E  G->F  H->F  D->F  A->G

Example 2 lists four admissible labelings with their min-max numbers
("--" is undec):

                A     B     C     D     E     F     G     H
        Lab1  out4  in7   in3   in3   out6  out2  in5   in1
        Lab2  out4  --    in3   --    --    out2  --    in1
        Lab3  out4  --    --    in3   --    out2  --    in1
        Lab4  out∞  in∞   --    --    out∞  --    in∞   in1

The example's claims, each checked below:

  1. Lab1 .. Lab4 are admissible (Def. 2.2).
  2. Their min-max numbers (Def. 2.5) are those of the table.
  3. Lab1 is the grounded labeling (Def. 2.4), the one shown in Fig. 1b
     (in: B, C, D, G, H; out: A, E, F).
  4. Lab1 is the only complete labeling of the AF.
  5. The prose order of the grounded numbers: the unattacked argument H
     gets 1, F gets 2, C and D get 3, A gets 4, G 5, E 6, and B 7.
  6. Lab2 and Lab3 keep the grounded labels of the arguments of the
     witnesses W1 (Fig. 1c: C->A, F->C, H->F) and W2 (Fig. 1d: D->A,
     F->D, H->F), and label all other arguments undec.  Also checked:
     W1 and W2 are AF witnesses of A (Def. 6.5), and the only ones.
  7. Lab1, Lab2, and Lab3 are strongly admissible (Def. 2.6: all numbers
     finite); Lab4 is admissible but not strongly admissible.
  8. In Lab4, A, B, E, and G rely on the cycle A->G->E->B->A: it is a
     cycle of attacks of the AF, and exactly these four arguments get
     infinite numbers, while H still gets 1.
  9. A has number 4 in Lab1, Lab2, and Lab3, and infinity in Lab4.
 10. (The paragraph after Prop. 2.3.)  Restricting Lab4 to the arguments
     with finite numbers labels only H in and all others undec; and in the
     grounded labeling, following attackers from A through C and F to the
     unattacked argument H gives the numbers 4, 3, 2, 1.

Claim 4 is checked by brute force over all 3^8 labelings, the "only ones"
part of claim 6 by enumerating all subgraphs; the rest follow the paper's
definitions directly.  Uses the shared AF library af_oracle.py (grounded
labeling, min-max numbering with infinity encoded as None, AF witnesses).

Run:  python3 ex29_examples.py      (prints a table, exits 1 on any failure)
"""
import itertools
import sys
from collections import defaultdict

from af_oracle import grounded, mm, is_af_witness, subgraphs

INF = None   # af_oracle's encoding of an infinite min-max number

# ------------------------------------------------------------------ the AF
A = list('ABCDEFGH')
R = [('B', 'A'), ('C', 'A'), ('D', 'A'), ('E', 'B'), ('F', 'C'), ('F', 'D'),
     ('G', 'E'), ('G', 'F'), ('H', 'F'), ('D', 'F'), ('A', 'G')]
QUERY = 'A'

attackers = defaultdict(set)
for u, v in R:
    attackers[v].add(u)


# ------------------------------------------------- Def. 2.2 (labelings)
def admissible(lab):
    """in: every attacker is out.  out: some attacker is in."""
    for x in A:
        if lab[x] == 'in' and not all(lab[y] == 'out' for y in attackers[x]):
            return False
        if lab[x] == 'out' and not any(lab[y] == 'in' for y in attackers[x]):
            return False
    return True


def complete(lab):
    """Admissible, and undec only when some attacker is undec and none is in."""
    if not admissible(lab):
        return False
    for x in A:
        if lab[x] == 'undec':
            labs = {lab[y] for y in attackers[x]}
            if 'undec' not in labs or 'in' in labs:
                return False
    return True


def strongly_admissible(lab):
    """Def. 2.6: admissible and no argument numbered infinity."""
    return admissible(lab) and INF not in mm(A, R, lab).values()


def restrict_to_finite(lab):
    """Prop. 2.3: keep finitely numbered arguments, make the rest undec."""
    num = mm(A, R, lab)
    return {x: (lab[x] if num.get(x, INF) is not INF else 'undec') for x in A}


# ------------------------------------- the example's labelings, as stated
def labeling(**given):
    """Arguments not mentioned are undec."""
    return {x: given.get(x, 'undec') for x in A}


LAB = {
    'Lab1': labeling(A='out', B='in', C='in', D='in', E='out', F='out', G='in', H='in'),
    'Lab2': labeling(A='out', C='in', F='out', H='in'),
    'Lab3': labeling(A='out', D='in', F='out', H='in'),
    'Lab4': labeling(A='out', B='in', E='out', G='in', H='in'),
}

# The example's min-max numbers (in/out arguments only).
MM_CLAIMED = {
    'Lab1': dict(A=4, B=7, C=3, D=3, E=6, F=2, G=5, H=1),
    'Lab2': dict(A=4, C=3, F=2, H=1),
    'Lab3': dict(A=4, D=3, F=2, H=1),
    'Lab4': dict(A=INF, B=INF, E=INF, G=INF, H=1),
}
STRONGLY_ADMISSIBLE = {'Lab1', 'Lab2', 'Lab3'}

# Fig. 1b: the grounded labeling.
FIG_1B = labeling(B='in', C='in', D='in', G='in', H='in', A='out', E='out', F='out')

# Figs. 1c and 1d: the two witnesses of A, as attack sets.
W1 = {('C', 'A'), ('F', 'C'), ('H', 'F')}
W2 = {('D', 'A'), ('F', 'D'), ('H', 'F')}

# ------------------------------------------------------------------ checks
failures = []


def check(ok, what):
    print(('  ok    ' if ok else '  FAIL  ') + what)
    if not ok:
        failures.append(what)


def show(num):
    return ' '.join(f'{x}{"∞" if v is INF else v}' for x, v in num.items())


def args_of(W):
    return {a for e in W for a in e}


glab = grounded(A, R)

print('Claims 1, 2, 7: each labeling')
for name, lab in LAB.items():
    num = mm(A, R, lab)
    print(f'  {name}: MM = {show(num)}')
    check(admissible(lab), f'{name} admissible')
    check(num == MM_CLAIMED[name], f'{name} min-max numbers as in the table')
    check(strongly_admissible(lab) == (name in STRONGLY_ADMISSIBLE),
          f'{name} {"is" if name in STRONGLY_ADMISSIBLE else "is not"} strongly admissible')

print('Claim 3: grounded labeling')
check(glab == LAB['Lab1'], 'grounded labeling is Lab1')
check(glab == FIG_1B, 'grounded labeling is the one of Fig. 1b')

print('Claim 4: complete labelings, by brute force over 3^8 labelings')
all_labs = [dict(zip(A, v)) for v in itertools.product(('in', 'out', 'undec'), repeat=len(A))]
found = [lab for lab in all_labs if complete(lab)]
check(found == [LAB['Lab1']], f'Lab1 is the only complete labeling (found {len(found)})')

print('Claim 5: the order of the grounded numbers in the prose')
g = mm(A, R, glab)
check(not attackers['H'], 'H is unattacked')
check([g[x] for x in 'HFCDAGEB'] == [1, 2, 3, 3, 4, 5, 6, 7],
      'H 1, F 2, C and D 3, A 4, G 5, E 6, B 7')

print('Claim 6: Lab2 and Lab3 from the witnesses of Figs. 1c and 1d')
for name, W in (('Lab2', W1), ('Lab3', W2)):
    keep = args_of(W)
    check(LAB[name] == {x: (glab[x] if x in keep else 'undec') for x in A},
          f'{name} = grounded labels on {"".join(sorted(keep))}, undec elsewhere')
for wname, W in (('W1', W1), ('W2', W2)):
    check(W <= set(R), f'{wname} consists of attacks of the AF')
    check(is_af_witness(A, R, glab, QUERY, args_of(W), W), f'{wname} is an AF witness of A')
wits = {frozenset(r) for a, r in subgraphs(A, R, QUERY)
        if is_af_witness(A, R, glab, QUERY, a, r)}
check(wits == {frozenset(W1), frozenset(W2)},
      f'W1 and W2 are the only AF witnesses of A (found {len(wits)})')

print('Claim 8: the cycle behind Lab4')
cycle = [('A', 'G'), ('G', 'E'), ('E', 'B'), ('B', 'A')]
check(all(e in R for e in cycle), 'A->G->E->B->A is a cycle of attacks')
num4 = mm(A, R, LAB['Lab4'])
check({x for x, v in num4.items() if v is INF} == set('ABEG'),
      'exactly A, B, E, G are numbered infinity in Lab4')
check(num4['H'] == 1, 'H is numbered 1 in Lab4')

print('Claim 9: the number of A depends on the labeling')
check([mm(A, R, LAB[k])['A'] for k in ('Lab1', 'Lab2', 'Lab3', 'Lab4')] == [4, 4, 4, INF],
      'A is 4 under Lab1, Lab2, Lab3 and infinity under Lab4')

print('Claim 10: the paragraph after Prop. 2.3')
check(restrict_to_finite(LAB['Lab4']) == labeling(H='in'),
      'restriction of Lab4 labels only H in, all others undec')
path = ['A', 'C', 'F', 'H']
check(all(path[i + 1] in attackers[path[i]] for i in range(3)),
      'C attacks A, F attacks C, H attacks F')
check([g[x] for x in path] == [4, 3, 2, 1], 'grounded numbers along A, C, F, H are 4, 3, 2, 1')

print()
print(f'{len(failures)} failure(s)')
sys.exit(1 if failures else 0)

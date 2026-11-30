"""Check claims about labelings and min-max numbers on the AF of the paper's Fig. 2c.

The five labelings Lab1..Lab5 are defined here; the paper's running example
(Example 2, on the AF of Fig. 1a) is checked by ex29_examples.py.

The AF of Fig. 2c:

        A --> B --> C --> E <--> F
              ^           ^
        G <-> H           D

The claims, each checked below:

  1. F has exactly three complete labelings, Lab1, Lab2, Lab3
     (they differ only on the G <-> H cycle).
  2. Lab4 and Lab5 are admissible but not complete.
  3. Lab3 is the grounded labeling.
  4. The min-max numbers (Def. 2.5) of Lab1..Lab5 are as stated.
     The point: MM depends on the labeling.  Argument E
     gets 2 under Lab1, 4 under Lab4, infinity under Lab5.
  5. Lab3 and Lab4 are strongly admissible (Def. 2.6: no infinite MM);
     Lab1, Lab2 and Lab5 are not.
  6. Prop. 2.3: restricting Lab1 to its finitely numbered arguments
     gives Lab3, which is strongly admissible.
  7. Fig. 2d prints the grounded labeling's MM numbers; they match Lab3.
  8. (The link to Sect. 3.3.)  Thm. 3.7:
     for an admissible labeling Lab with W = in(Lab) u out(Lab),
     MM_Lab(x) = R(x) + 1, where R is the remoteness of the dual game
     restricted to W.  So MM is remoteness of a labeling-dependent
     subgame, while R of the full game does not depend on any labeling.
     Lab4 shows it: dropping D from the game turns E's countdown from
     2 (via D) into 4 (via C).

Claim 1 is checked by brute force over all 3^8 labelings; the rest follow
the paper's definitions directly.  Uses the shared AF library af_oracle.py
(grounded labeling, min-max numbering; infinity is encoded as None).

Run:  python3 fig2c_examples.py      (prints a table, exits 1 on any failure)
"""
import itertools
import sys
from collections import defaultdict

from af_oracle import grounded, mm
from game_oracle import solve

INF = None   # af_oracle's encoding of an infinite min-max number

# ------------------------------------------------------------------ the AF
A = list('ABCDEFGH')
R = [('A', 'B'), ('B', 'C'), ('C', 'E'), ('D', 'E'), ('E', 'F'),
     ('F', 'E'), ('G', 'H'), ('H', 'G'), ('H', 'B')]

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


# ------------------------------------------------------- the labelings
def labeling(**given):
    """Arguments not mentioned are undec."""
    return {x: given.get(x, 'undec') for x in A}


base = dict(A='in', B='out', C='in', D='in', E='out', F='in')
LAB = {
    'Lab1': labeling(**base, G='in', H='out'),
    'Lab2': labeling(**base, G='out', H='in'),
    'Lab3': labeling(**base),                                   # G, H undec
    'Lab4': labeling(A='in', B='out', C='in', E='out', F='in'),  # D undec
    'Lab5': labeling(E='out', F='in'),
}

# The claimed min-max numbers.
MM_CLAIMED = {
    'Lab1': dict(A=1, B=2, C=3, D=1, E=2, F=3, G=INF, H=INF),
    'Lab2': dict(A=1, B=2, C=3, D=1, E=2, F=3, G=INF, H=INF),
    'Lab3': dict(A=1, B=2, C=3, D=1, E=2, F=3),
    'Lab4': dict(A=1, B=2, C=3, E=4, F=5),
    'Lab5': dict(E=INF, F=INF),
}
COMPLETE = {'Lab1', 'Lab2', 'Lab3'}
STRONGLY_ADMISSIBLE = {'Lab3', 'Lab4'}

# Fig. 2d, in/out arguments only.
FIG_1D = dict(A=1, B=2, C=3, D=1, E=2, F=3)

# ------------------------------------------------------------------ checks
failures = []


def check(ok, what):
    print(('  ok    ' if ok else '  FAIL  ') + what)
    if not ok:
        failures.append(what)


def show(num):
    return ' '.join(f'{x}{"∞" if v is INF else v}' for x, v in num.items())


print('Claim 1: complete labelings, by brute force over 3^8 labelings')
all_labs = [dict(zip(A, v)) for v in itertools.product(('in', 'out', 'undec'), repeat=len(A))]
found = [lab for lab in all_labs if complete(lab)]
check(len(found) == 3, f'exactly three complete labelings (found {len(found)})')
check(all(LAB[k] in found for k in COMPLETE), 'they are Lab1, Lab2, Lab3')

print('Claims 2-5: each labeling')
for name, lab in LAB.items():
    num = mm(A, R, lab)
    print(f'  {name}: MM = {show(num)}')
    check(admissible(lab), f'{name} admissible')
    check(complete(lab) == (name in COMPLETE),
          f'{name} {"is" if name in COMPLETE else "is not"} complete')
    check(num == MM_CLAIMED[name], f'{name} min-max numbers as claimed')
    check(strongly_admissible(lab) == (name in STRONGLY_ADMISSIBLE),
          f'{name} {"is" if name in STRONGLY_ADMISSIBLE else "is not"} strongly admissible')

print('Claim 3: grounded labeling')
check(grounded(A, R) == LAB['Lab3'], 'grounded labeling is Lab3')

print('Claim 4: MM depends on the labeling (argument E)')
check([mm(A, R, LAB[k])['E'] for k in ('Lab1', 'Lab4', 'Lab5')] == [2, 4, INF],
      'E is 2 under Lab1, 4 under Lab4, infinity under Lab5')

print('Claim 6: Prop. 2.3 on Lab1')
check(restrict_to_finite(LAB['Lab1']) == LAB['Lab3'], 'restriction of Lab1 is Lab3')

print('Claim 7: Fig. 2d')
check(mm(A, R, LAB['Lab3']) == FIG_1D, 'Fig. 2d numbers match MM of Lab3')
# Note: Fig. 2d also prints G.∞ and H.∞, but G and H are undec in Lab3 and
# Def. 2.5 numbers only in/out arguments.

print('Claim 8: Thm. 3.7, MM = R + 1 on the restricted dual game')
for name, lab in LAB.items():
    W = [x for x in A if lab[x] != 'undec']
    # dual game: a move x -> y for every attack y -> x, kept inside W
    moves = {x: [y for y in attackers[x] if y in W] for x in W}
    rem = solve(W, moves)
    num = mm(A, R, lab)
    ok = all((num[x] is INF and rem[x] == float('inf')) or num[x] == rem[x] + 1
             for x in W)
    check(ok, f'{name}: MM = R+1 on G|W, W = {"".join(W)}')

print()
print(f'{len(failures)} failure(s)')
sys.exit(1 if failures else 0)

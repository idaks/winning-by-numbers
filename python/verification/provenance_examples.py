"""All five provenance notions on two small AFs.

AFs:
  fig2c    the paper's Fig. 2c:  A->B, B->C, H->B, C->E, D->E, E<->F, G<->H
  toy      c->b, b->x, d->b, f->d, c->f   (x has two defenses, and one witness
           of x has an in-set that is not subset-minimal)

For an AF the dual game has a move x -> y for every attack y -> x
(Sect. 3.3).  Remoteness R comes from game_oracle.solve; in-arguments are
lost positions (even R), out-arguments won (odd R), undec drawn.

For each query argument x this prints, as ATTACKS (y->x, not game moves):
  P_pt   potential provenance  (Def. 4.1: everything reachable)
  P_ac   actual provenance     (Def. 4.3: no blunders)
  P_ps   positional provenance (Def. 5.2; the union of the witnesses, Thm. 5.3)
  P_pr   primary provenance    (Def. 4.4: countdown moves only)
  P_mc   cardinality-minimal   (Def. 5.7: union of the smallest witnesses;
                                size = number of lost positions)
  witnesses, each with its in-set, i.e. its AF-side argument set
  minimal the subset-minimal strongly admissible sets that contain x
          (for in arguments only; cf. Prop. 6.7)

Run:  python3 provenance_examples.py [fig2c|toy]
"""
import itertools
import sys
from collections import defaultdict

from game_oracle import solve, val, aprov, witnesses, witness_size, INF

AFS = {
    'fig2c': [('A', 'B'), ('B', 'C'), ('H', 'B'), ('C', 'E'), ('D', 'E'),
              ('E', 'F'), ('F', 'E'), ('G', 'H'), ('H', 'G')],
    'toy': [('c', 'b'), ('b', 'x'), ('d', 'b'), ('f', 'd'), ('c', 'f')],
}


def dual_game(attacks):
    V = sorted({a for e in attacks for a in e})
    E = {v: sorted(y for (y, x) in attacks if x == v) for v in V}
    return V, E


def reach(x, edges):
    succ = defaultdict(list)
    for u, v in edges:
        succ[u].append(v)
    seen, stack, out = {x}, [x], set()
    while stack:
        u = stack.pop()
        for v in succ[u]:
            out.add((u, v))
            if v not in seen:
                seen.add(v)
                stack.append(v)
    return out


def strongly_admissible(S, attacks):
    """S is the least fixpoint of 'defended by what is already built', inside S."""
    att = defaultdict(set)
    for y, x in attacks:
        att[x].add(y)
    T = set()
    while True:
        T2 = {a for a in S if all(any((t, b) in attacks for t in T) for b in att[a])}
        if T2 == T:
            return T == set(S)
        T = T2


def minimal_sa_sets(x, attacks, V):
    sa = [set(S) for k in range(1, len(V) + 1) for S in itertools.combinations(V, k)
          if x in S and strongly_admissible(S, attacks)]
    return [S for S in sa if not any(T < S for T in sa)]


def as_attacks(game_edges):
    """Game move u -> v is the attack v -> u."""
    return ' '.join(f'{v}>{u}' for (u, v) in sorted(game_edges, key=lambda e: (e[1], e[0])))


def show(name):
    attacks = AFS[name]
    V, E = dual_game(attacks)
    R = solve(V, E)
    print(f'== {name}:  ' + ' '.join(f'{y}>{x}' for y, x in attacks))
    print('   R: ' + ' '.join(f'{v}{"∞" if R[v] == INF else R[v]}' for v in V))
    for x in V:
        if val(R, x) == 'drawn':
            continue
        nodes, A_edges = aprov(V, E, R, x)
        P_edges = reach(x, {(u, v) for u in V for v in E[u]})
        M_edges = reach(x, {(u, v) for (u, v) in A_edges
                            if val(R, u) != 'won' or R[v] == R[u] - 1})
        W = witnesses(nodes, A_edges, R, x)
        Ps_edges = set().union(*W)
        smallest = min(witness_size(w, R, x) for w in W)
        C_edges = set().union(*[w for w in W if witness_size(w, R, x) == smallest])
        status = 'in' if val(R, x) == 'lost' else 'out'
        print(f'\n   query {x} ({status}, R={R[x]}, MM={R[x] + 1})')
        for label, es in (('P_pt ', P_edges), ('P_ac ', A_edges), ('P_ps ', Ps_edges),
                          ('P_pr ', M_edges), ('P_mc ', C_edges)):
            print(f'     {label} {as_attacks(es)}')
        for i, w in enumerate(W, 1):
            ins = sorted({u for e in w for u in e if val(R, u) == 'lost'} | {x} if status == 'in'
                         else {u for e in w for u in e if val(R, u) == 'lost'})
            print(f'     W{i}     {as_attacks(w)}    in-set {{{",".join(ins)}}}')
        if status == 'in':
            minimal_sets = minimal_sa_sets(x, set(attacks), V)
            print('     minimal ' + '  '.join('{' + ','.join(sorted(S)) + '}' for S in minimal_sets))


if __name__ == "__main__":
    for name in (sys.argv[1:] or AFS):
        show(name)
        print()

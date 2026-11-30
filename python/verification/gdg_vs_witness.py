"""Grounded discussion game (GDG) runs vs. AF witnesses (grounded semantics).

GDG rules: Caminada, "Argumentation semantics as formal discussion", Handbook
of Formal Argumentation 1 (2018), Sect. 6, Defs. 15-16. All discussions are
enumerated over all proponent and opponent choices, up to CONCEDE(main).

A witness W is COMPATIBLE with a won run if in(W) is within the CONCEDE set,
out(W) is within the RETRACT set, and each attack a->b of W on an out-argument
b has CONCEDE(a) before RETRACT(b). W FITS the run if also in(W) = CONCEDE set
and out(W) = RETRACT set.

For each in-argument x of a random AF (or the named AFs):
  T1  every won run has a compatible witness
  T2  count won runs that FIT more than one witness (so no unique witness)
  T3  lowest-number proponent: every won run has a compatible primary witness
  T4  every witness of x is compatible with some won run
  T5  every primary witness is compatible with some lowest-number won run
  T6  picking, for each retracted b, its first-conceded attacker gives a witness
      compatible with the run (the proof of T1, checked here)

Run:  python3 gdg_vs_witness.py [trials]
"""
import random
import sys
from collections import defaultdict

from game_oracle import solve, val, aprov, witnesses
from provenance_examples import dual_game


def runs(x, att, mm=None, cap=20000):
    """All terminated grounded discussions for x, as move lists. att[a] = attackers of a."""
    done = []

    def repeat(ms):
        seen = [a for m, a in ms if m in ('HTB', 'CB')]
        return len(seen) != len(set(seen))

    def step(ms):
        if len(done) >= cap:
            return
        if repeat(ms):
            done.append(ms)
            return
        said = lambda m: {a for k, a in ms if k == m}
        htb, cb, con, ret = said('HTB'), said('CB'), said('CONCEDE'), said('RETRACT')
        op = [('CONCEDE', a) for a in sorted(htb - con) if set(att[a]) <= ret]
        op += [('RETRACT', a) for a in sorted(cb - ret) if set(att[a]) & con]
        if op:
            for m in op:
                step(ms + [m])
            return
        nxt = []
        last = ms[-1]
        if last[0] == 'CB':
            cand = sorted(att[last[1]])
            if mm is not None:
                ins = [a for a in cand if a in mm and mm[a][0] == 'in']
                if ins:
                    lo = min(mm[a][1] for a in ins)
                    cand = [a for a in ins if mm[a][1] == lo]
            nxt = [('HTB', a) for a in cand]
        else:
            open_htb = [a for k, a in ms if k == 'HTB' and a not in con]
            if open_htb:
                nxt = [('CB', b) for b in sorted(att[open_htb[-1]]) if b not in ret]
        if not nxt:
            done.append(ms)
            return
        for m in nxt:
            step(ms + [m])

    step([('HTB', x)])
    return done, len(done) >= cap


def analyze(attacks, x, Vg, E, R):
    att = defaultdict(list)
    for y, z in attacks:
        att[z].append(y)
    nodes, A = aprov(Vg, E, R, x)
    W = []
    for w in witnesses(nodes, A, R, x):
        ins = frozenset({u for e in w for u in e if val(R, u) == 'lost'} | {x})
        outs = frozenset({u for e in w for u in e if val(R, u) == 'won'})
        prim = all(R[v] == R[u] - 1 for (u, v) in w if val(R, u) == 'won')
        W.append((w, ins, outs, prim))
    mm = {a: ('in' if val(R, a) == 'lost' else 'out', R[a] + 1)
          for a in Vg if val(R, a) in ('lost', 'won')}

    def won(ms):
        return ms[:ms.index(('CONCEDE', x)) + 1] if ('CONCEDE', x) in ms else None

    def compat(ms):
        at = {m: i for i, m in enumerate(ms)}
        con = {a for k, a in ms if k == 'CONCEDE'}
        ret = {a for k, a in ms if k == 'RETRACT'}
        out = []
        for w in W:
            if not (w[1] <= con and w[2] <= ret):
                continue
            # game move u->v is the attack v->u
            if all(at[('CONCEDE', v)] < at[('RETRACT', u)]
                   for (u, v) in w[0] if val(R, u) == 'won'):
                out.append(w)
        return out, con, ret

    def first_conceded(ms):
        at = {m: i for i, m in enumerate(ms)}
        edges, todo, done = set(), [x], set()
        while todo:
            a = todo.pop()
            if a in done:
                continue
            done.add(a)
            for b in att[a]:
                edges.add((a, b))          # game move a->b: b attacks in-argument a
                y = min((c for c in att[b] if ('CONCEDE', c) in at),
                        key=lambda c: at[('CONCEDE', c)])
                edges.add((b, y))
                todo.append(y)
        return frozenset(edges)

    res = dict(won=0, t1=0, t2=0, t3=0, low=0, t4=0, t5=0, t6=0)
    allr = {tuple(w) for w in map(won, runs(x, att)[0]) if w}
    seen = set()
    for ms in allr:
        ms = list(ms)
        res['won'] += 1
        c, con, ret = compat(ms)
        res['t1'] += not c
        res['t2'] += sum(1 for w in c if w[1] == con and w[2] == ret) > 1
        seen |= {w[0] for w in c}
        res['t6'] += first_conceded(ms) not in {w[0] for w in c}
    res['t4'] = sum(w[0] not in seen for w in W)
    low = {tuple(w) for w in map(won, runs(x, att, mm)[0]) if w}
    bad = []
    seenlow = set()
    for ms in low:
        ms = list(ms)
        res['low'] += 1
        c = compat(ms)[0]
        seenlow |= {w[0] for w in c}
        if not any(w[3] for w in c):
            res['t3'] += 1
            bad.append(ms)
    res['t5'] = sum(w[3] and w[0] not in seenlow for w in W)
    return res, W, bad


NAMED = {
    # lowest-number proponent, yet no primary witness: opponent plays CB(p) first
    'not-primary': [('z', 'p'), ('p', 'x'), ('q', 'x'), ('d', 'q'), ('z', 'q'),
                    ('f', 'z'), ('c', 'f')],
    # q has two conceded attackers; the run does not say which one counts
    # primary witness {a>c, e>d} has no run: once a is conceded, d goes out through a
    'no-run': [('a', 'c'), ('e', 'c'), ('a', 'd'), ('e', 'd'), ('c', 'x'), ('d', 'x')],
    'not-unique': [('c', 'p'), ('d', 'r'), ('c', 'q'), ('d', 'q'),
                   ('p', 'x'), ('q', 'x'), ('r', 'x')],
}

if __name__ == '__main__':
    for name, ex in NAMED.items():
        Vg, E = dual_game(ex)
        R = solve(Vg, E)
        res, W, bad = analyze(ex, 'x', Vg, E, R)
        print(name, res, 'MM', {a: R[a] + 1 for a in sorted(Vg)})
        for w in W:
            print('  W', sorted(f'{v}>{u}' for u, v in w[0]), 'in', sorted(w[1]), 'primary', w[3])
        for ms in bad:
            print('  bad run', ' '.join(f'{k}({a})' for k, a in ms))
    trials = int(sys.argv[1]) if len(sys.argv) > 1 else 1500
    rng = random.Random(7)
    tot = defaultdict(int)
    for _ in range(trials):
        n = rng.randint(3, 7)
        V = [chr(ord('a') + i) for i in range(n)]
        attacks = sorted((u, v) for u in V for v in V if u != v and rng.random() < 0.3)
        if not attacks:
            continue
        Vg, E = dual_game(attacks)
        R = solve(Vg, E)
        for x in Vg:
            if val(R, x) != 'lost':
                continue
            r, W, _ = analyze(attacks, x, Vg, E, R)
            tot['queries'] += 1
            tot['witnesses'] += len(W)
            for k, v in r.items():
                tot[k] += v
    print(dict(tot))

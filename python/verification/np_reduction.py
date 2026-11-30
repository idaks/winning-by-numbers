"""The reduction from 2VDP to POSITIONAL EDGE in the proof of Lemma 5.10,
checked by brute force on random instances.

A 2VDP instance is a directed graph H with distinct nodes s1, t1, s2, t2.
It is a yes-instance iff H has vertex-disjoint simple paths s1 ~> t1 and
s2 ~> t2.  The reduction
  1. deletes the edge (t1, s2) from H, if present;
  2. deletes every node that cannot reach t2 in H+ = H + (t1, s2), and
     answers "no" if s1, t1, s2, or t2 is deleted;
  3. builds the game G:
       node v of H       ->  node v
       edge (u, v) of H  ->  node <u,v> with moves u -> <u,v> -> v
       bridge            ->  node <t1,s2> with moves t1 -> <t1,s2> -> s2
       sink              ->  terminal <t> with the move t2 -> <t>
  4. answers "no" if P_ac(s1) does not contain the bridge move
     (t1, <t1,s2>), and otherwise asks whether that move is positional for
     the query s1.

The script checks that steps 2 and 4 answer "no" only on no-instances, and
that on the remaining instances the claims of the proof hold:
  C1  <t> is the only terminal of G
  C2  every node of H is won, every <u,v> is lost, and no node is drawn
  C3  every lost node except <t> has exactly one successor
  C4  P_ac(s1) is the part of G reachable from s1
  C5  the bridge move is positional  iff  H is a yes-instance
"""
import random
from game_oracle import solve, val, aprov, brute_force_P_ps

S1, T1, S2, T2 = 's1', 't1', 's2', 't2'
BRIDGE, SINK = '<t1,s2>', '<t>'


def two_vdp(VH, EH):
    """Brute force: are there vertex-disjoint simple paths s1 ~> t1, s2 ~> t2?"""
    succ = {v: [] for v in VH}
    for (u, v) in EH: succ[u].append(v)
    def paths(a, b):
        """Node sets of the simple paths from a to b."""
        out = []
        def go(cur, seen):
            if cur == b:
                out.append(seen); return
            for w in succ[cur]:
                if w not in seen:
                    go(w, seen | {w})
        go(a, {a})
        return out
    return any(not (P1 & P2) for P1 in paths(S1, T1) for P2 in paths(S2, T2))


def preprocess(VH, EH):
    """Steps 1 and 2.  Returns the reduced (VH, EH), or None for "no"."""
    EH = [e for e in EH if e != (T1, S2)]
    pred = {v: [] for v in VH}
    for (u, v) in EH + [(T1, S2)]: pred[v].append(u)
    keep, stk = {T2}, [T2]                    # the nodes that reach t2 in H+
    while stk:
        c = stk.pop()
        for p in pred[c]:
            if p not in keep: keep.add(p); stk.append(p)
    if not {S1, T1, S2, T2} <= keep:
        return None
    return ([v for v in VH if v in keep],
            [(u, v) for (u, v) in EH if u in keep and v in keep])


def build_G(VH, EH):
    """Step 3.  Returns the game as (nodes, successor lists)."""
    E = {v: [] for v in VH}
    for (u, v) in EH + [(T1, S2)]:
        m = f"<{u},{v}>"
        E[u].append(m); E[m] = [v]
    E[T2].append(SINK); E[SINK] = []
    return list(E), E


if __name__ == "__main__":
    random.seed(31337)
    names = [S1, T1, S2, T2, 'p', 'q']
    n = no_step2 = no_step4 = wrong_no = built = built_yes = 0
    claims = {'C1': '<t> is the only terminal',
              'C2': 'nodes of H won, <u,v> lost, none drawn',
              'C3': 'every lost node but <t> has one successor',
              'C4': 'P_ac(s1) = the part of G reachable from s1',
              'C5': 'bridge move positional <=> yes-instance'}
    holds = dict.fromkeys(claims, 0)
    for trial in range(3000):
        VH = names[:random.choice([4, 5, 6])]
        pairs = [(u, v) for u in VH for v in VH if u != v]
        EH = random.sample(pairs, random.randint(2, min(len(pairs), 9)))
        yes = two_vdp(VH, EH)
        n += 1
        reduced = preprocess(VH, EH)
        if reduced is None:
            no_step2 += 1; wrong_no += yes
            continue
        V, E = build_G(*reduced)
        R = solve(V, E)
        nodes, edges = aprov(V, E, R, S1)
        if (T1, BRIDGE) not in edges:
            no_step4 += 1; wrong_no += yes
            continue
        built += 1; built_yes += yes
        holds['C1'] += [v for v in V if not E[v]] == [SINK]
        holds['C2'] += all(val(R, v) == ('lost' if v.startswith('<') else 'won')
                           for v in V)
        holds['C3'] += all(len(E[v]) == 1
                           for v in V if val(R, v) == 'lost' and v != SINK)
        reach, stk = {S1}, [S1]
        while stk:
            c = stk.pop()
            for d in E[c]:
                if d not in reach: reach.add(d); stk.append(d)
        holds['C4'] += (nodes == reach
                        and edges == {(u, v) for u in reach for v in E[u]})
        holds['C5'] += ((T1, BRIDGE) in brute_force_P_ps(nodes, edges, R, S1)[0]) == yes
    print(f"instances: {n}")
    print(f"  answered \"no\" in step 2: {no_step2}, in step 4: {no_step4}; "
          f"yes-instances among them: {wrong_no}")
    print(f"  games built: {built}, {built_yes} of them from yes-instances")
    for c, text in claims.items():
        print(f"  {c}  {text:44s}: holds on {holds[c]}/{built}")

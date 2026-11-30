"""Fig. 6's witness enumeration without its last step, the consistency
filter at lost nodes.

At a lost node the procedure Witnesses combines one witness per successor.
Two of them may choose different moves at the same won node, and then the
combination is not a witness.  The filter removes these combinations.  This
script runs the procedure without the filter, on one hand-built game and on
random games, and reports
  - how often some returned edge set is not a witness,
  - whether the union of the returned sets still equals positional
    provenance, and
  - whether the union of the smallest returned sets still equals
    cardinality-minimal provenance (Def. 5.7).
"""
import itertools, random, sys
from collections import defaultdict
from game_oracle import (solve, val, aprov, is_witness, witnesses, witness_size,
                         rand_graph)


def witnesses_unfiltered(nodes, edges, R, x):
    """Procedure Witnesses of Fig. 6 without the filter.  Returns edge sets."""
    succ = defaultdict(list)
    for (u, w) in edges:
        succ[u].append(w)

    def W(V, v):               # V: the nodes on the path from x to v
        if val(R, v) == 'won':
            S = []
            for y in succ[v]:
                if y in V:
                    continue
                Sy = W(V | {v}, y)
                if Sy is not None:
                    S.extend(frozenset(w | {(v, y)}) for w in Sy)
            return S or None
        if not succ[v]:
            return [frozenset()]
        if any(y in V for y in succ[v]):
            return None
        per_successor = []
        for y in succ[v]:
            Sy = W(V | {v}, y)
            if Sy is None:
                return None
            per_successor.append([frozenset(w | {(v, y)}) for w in Sy])
        return [frozenset().union(*combo)
                for combo in itertools.product(*per_successor)]

    return W(frozenset(), x) or []


def compare(V, E, x):
    """Run the unfiltered procedure for the won or lost query x and compare
    the result with the witnesses found by brute force."""
    R = solve(V, E)
    nodes, edges = aprov(V, E, R, x)
    returned = witnesses_unfiltered(nodes, edges, R, x)
    true = witnesses(nodes, edges, R, x)
    def smallest_union(sets):
        m = min(witness_size(w, R, x) for w in sets)
        return set().union(*[w for w in sets if witness_size(w, R, x) == m])
    return dict(
        R=R, returned=returned, true=true,
        not_witnesses=[w for w in returned
                       if not is_witness(nodes, edges, R, x, set(w))],
        same_union=set().union(*returned) == set().union(*true),
        same_smallest_union=smallest_union(returned) == smallest_union(true),
    )


def hand_built_instance():
    """The lost query L reaches the won nodes u and v along two branches, and
    u and v lie on a common cycle u -> c -> v -> d -> u with exits to T1, T2."""
    E = {'L': ['P', 'Q'], 'P': ['a'], 'Q': ['b'], 'a': ['u'], 'b': ['v'],
         'u': ['c', 'T1'], 'v': ['d', 'T2'], 'c': ['v'], 'd': ['u'],
         'T1': [], 'T2': []}
    return list(E), E, 'L'


def random_games(trials, seed, nmax=8):
    rng = random.Random(seed)
    stats = dict(games=0, with_non_witness=0, union_differs=0,
                 smallest_union_differs=0)
    for _ in range(trials):
        n = rng.randint(5, nmax)
        V, E = rand_graph(n, rng.uniform(0.18, 0.4), rng)
        R = solve(V, E)
        candidates = [v for v in V if val(R, v) != 'drawn' and E[v]]
        if not candidates:
            continue
        x = rng.choice(candidates)
        if len(aprov(V, E, R, x)[1]) > 24:
            continue
        r = compare(V, E, x)
        stats['games'] += 1
        stats['with_non_witness'] += bool(r['not_witnesses'])
        stats['union_differs'] += not r['same_union']
        stats['smallest_union_differs'] += not r['same_smallest_union']
    return stats


if __name__ == '__main__':
    sys.setrecursionlimit(10000)
    V, E, x = hand_built_instance()
    r = compare(V, E, x)
    print("hand-built instance, query", x)
    print("  values:", {v: val(r['R'], v) for v in V})
    print(f"  the unfiltered procedure returns {len(r['returned'])} edge sets, "
          f"{len(r['not_witnesses'])} of them not a witness")
    for w in r['not_witnesses']:
        print("    not a witness:", sorted(w))
    print(f"  witnesses by brute force: {len(r['true'])}")
    print(f"  union equals positional provenance: {r['same_union']}")
    print(f"  union of the smallest sets equals cardinality-minimal provenance: "
          f"{r['same_smallest_union']}")
    for seed in range(1, 6):
        print(f"random games, seed {seed}: {random_games(3000, seed)}")

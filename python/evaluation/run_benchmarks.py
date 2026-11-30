#!/usr/bin/env python3
"""
Benchmark (Sect. 5.4, Fig. 10): witness enumeration (Fig. 6) vs. the
SCC-based algorithm (Fig. 8) for positional provenance on graphs with
disjoint cycles.  In the CSV columns, "naive" denotes witness enumeration
and "scc_arc" the SCC-based algorithm.

Four graph families:
  1. Wide:   k parallel 4-cycles under a shared LOST node (2^k witnesses)
  2. Deep:   chain of k 4-cycles in series (k witnesses)
  3. Fat:    single cycle of 2k nodes with k exits (k witnesses)
  4. Random: k cycles joined by random edges that form no further cycle
             (fixed seeds, 5 graphs per k)

Writes one CSV file per family into this directory, replacing the published
data there.  The gnuplot scripts plot these files.
"""

import csv
import os
import random
import statistics
import sys
import time

sys.setrecursionlimit(10000)     # both algorithms recurse along paths of the graph
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from provenance import Graph, P_ac
from positional_prov_enumeration import P_ps_enumeration, enumerate_witnesses
from positional_prov_scc import P_ps_scc


# ---------- Graph generators ----------

def make_wide(k: int) -> tuple[Graph, str]:
    """k parallel 4-cycles under a shared LOST hub node.
    Witness count = 2^k (cross-product at the hub)."""
    g: Graph = {}
    g['root'] = {'hub'}
    g['hub'] = set()
    for c in range(k):
        ns = [f'c{c}n{i}' for i in range(4)]
        for n in ns:
            g[n] = set()
        for i in range(4):
            g[ns[i]].add(ns[(i + 1) % 4])
        g[f't{c}a'] = set()
        g[f't{c}b'] = set()
        g[ns[0]].add(f't{c}a')
        g[ns[2]].add(f't{c}b')
        g['hub'].add(ns[0])
    return g, 'root'


def make_deep(k: int) -> tuple[Graph, str]:
    """Chain of k 4-cycles connected end-to-end.
    Witness count = k (linear)."""
    g: Graph = {}
    g['root'] = set()
    prev = 'root'
    for c in range(k):
        ns = [f'c{c}w0', f'c{c}l0', f'c{c}w1', f'c{c}l1']
        for n in ns:
            g[n] = set()
        g[ns[0]].add(ns[1])
        g[ns[1]].add(ns[2])
        g[ns[2]].add(ns[3])
        g[ns[3]].add(ns[0])
        g[f't{c}'] = set()
        g[ns[0]].add(f't{c}')
        con = f'con{c}'
        g[con] = set()
        g[ns[2]].add(con)
        g[prev].add(ns[0])
        prev = con
    g['tfinal'] = set()
    g[prev].add('tfinal')
    return g, 'root'


def make_fat(k: int) -> tuple[Graph, str]:
    """Single cycle of 2k nodes (k WON + k LOST), every WON with
    an exit. Witness count = k."""
    g: Graph = {}
    g['root'] = set()
    cs = 2 * k
    ns = [f'n{i}' for i in range(cs)]
    for n in ns:
        g[n] = set()
    for i in range(cs):
        g[ns[i]].add(ns[(i + 1) % cs])
    for i in range(0, cs, 2):
        t = f't{i // 2}'
        g[t] = set()
        g[ns[i]].add(t)
    g['root'].add(ns[1])
    return g, 'root'


def make_random(seed: int, k: int) -> tuple[Graph, str] | None:
    """k cycles of length 4, 6, or 8, each with one or two exits to terminals,
    joined by random edges from later cycles to earlier ones.  Returns None
    if the actual provenance of the root does not have disjoint cycles."""
    rng = random.Random(seed)
    g: Graph = {}
    components: list[list[str]] = []
    nid = 0

    for c in range(k):
        clen = rng.choice([4, 6, 8])
        ns = [f'r{c}n{i}' for i in range(clen)]
        nid += clen
        for n in ns:
            g[n] = set()
        for i in range(clen):
            g[ns[i]].add(ns[(i + 1) % clen])
        # exits: one or two nodes at even positions get a move to a terminal
        won_idx = list(range(0, clen, 2))
        for idx in rng.sample(won_idx, min(rng.randint(1, 2), len(won_idx))):
            t = f'rt{nid}'
            nid += 1
            g[t] = set()
            g[ns[idx]].add(t)
        components.append(ns)

    # edges between cycles go from a later cycle to an earlier one
    for c in range(1, len(components)):
        num_edges = rng.randint(1, 2)
        for _ in range(num_edges):
            src = rng.choice(components[c])
            dst_comp = rng.randint(0, c - 1)
            dst = rng.choice(components[dst_comp])
            g[src].add(dst)

    root = 'root'
    g[root] = set()
    for comp in components[-2:]:
        g[root].add(comp[rng.randint(0, len(comp) - 1)])

    try:
        P_ps_scc(g, root)
    except ValueError:
        return None
    return g, root


# ---------- Timing ----------

def time_fn(fn, *args, warmup=1, repeats=10):
    """Time fn(*args) in milliseconds over `repeats` runs after `warmup` runs.
    Returns (minimum, median, standard deviation, and the minimum and maximum
    after dropping the fastest and the slowest run)."""
    for _ in range(warmup):
        fn(*args)
    times = []
    for _ in range(repeats):
        t0 = time.perf_counter()
        fn(*args)
        times.append((time.perf_counter() - t0) * 1000)
    t_min = min(times)
    t_med = statistics.median(times)
    t_std = statistics.stdev(times) if len(times) > 1 else 0.0
    trimmed = sorted(times)[1:-1] if len(times) > 2 else times
    t_tmin = min(trimmed)
    t_tmax = max(trimmed)
    return t_min, t_med, t_std, t_tmin, t_tmax


def count_witnesses(g: Graph, root: str) -> int:
    return len(enumerate_witnesses(P_ac(g, root)))


# ---------- Benchmark runners ----------

CSV_FIELDS = [
    'k', 'nodes', 'edges', 'pu_nodes', 'pu_edges', 'witnesses',
    'naive_ms_min', 'naive_ms_median', 'naive_ms_std',
    'naive_ms_tmin', 'naive_ms_tmax',
    'scc_arc_ms_min', 'scc_arc_ms_median', 'scc_arc_ms_std',
    'scc_arc_ms_tmin', 'scc_arc_ms_tmax',
]


def run_family(name: str, generator, sizes: list[int],
               ref_limit_ms=10000) -> list[dict]:
    """Time both algorithms on generator(k) for each k in sizes.  Once the
    median of witness enumeration exceeds ref_limit_ms, the larger sizes are
    timed with the SCC-based algorithm only."""
    rows = []
    skip_enum = False

    for k in sizes:
        g, root = generator(k)
        ac = P_ac(g, root)
        nv, ne = len(ac.nodes), len(ac.edges)

        # SCC-based timing
        scc_min, scc_med, scc_std, scc_tmin, scc_tmax = time_fn(
            P_ps_scc, g, root)

        # output size, and the result for the consistency check (not timed)
        ptime_out = P_ps_scc(g, root)
        ps_nodes = len(ptime_out.nodes)
        ps_edges = len(ptime_out.edges)

        if not skip_enum:
            # witness-enumeration timing
            enum_min, enum_med, enum_std, enum_tmin, enum_tmax = time_fn(
                P_ps_enumeration, g, root)

            # both algorithms must return the same subgraph
            ref_out = P_ps_enumeration(g, root)
            assert set(ref_out.edges.keys()) == set(ptime_out.edges.keys()), \
                f"{name} k={k}: edge mismatch"
            assert set(ref_out.nodes.keys()) == set(ptime_out.nodes.keys()), \
                f"{name} k={k}: node mismatch"

            n_wit = count_witnesses(g, root)

            rows.append({
                'k': k, 'nodes': nv, 'edges': ne,
                'pu_nodes': ps_nodes, 'pu_edges': ps_edges,
                'witnesses': n_wit,
                'naive_ms_min': round(enum_min, 3),
                'naive_ms_median': round(enum_med, 3),
                'naive_ms_std': round(enum_std, 3),
                'naive_ms_tmin': round(enum_tmin, 3),
                'naive_ms_tmax': round(enum_tmax, 3),
                'scc_arc_ms_min': round(scc_min, 3),
                'scc_arc_ms_median': round(scc_med, 3),
                'scc_arc_ms_std': round(scc_std, 3),
                'scc_arc_ms_tmin': round(scc_tmin, 3),
                'scc_arc_ms_tmax': round(scc_tmax, 3),
            })
            speedup = enum_med / scc_med if scc_med > 0.001 else float('inf')
            print(f"  {name} k={k:>4}: |V|={nv:>5} |P_ps|={ps_nodes:>4} "
                  f"W={n_wit:>10} enum={enum_med:>10.2f}ms "
                  f"scc={scc_med:>.2f}ms ({speedup:.0f}x)")

            if enum_med > ref_limit_ms:
                skip_enum = True
        else:
            rows.append({
                'k': k, 'nodes': nv, 'edges': ne,
                'pu_nodes': ps_nodes, 'pu_edges': ps_edges,
                'witnesses': '',
                'naive_ms_min': '', 'naive_ms_median': '', 'naive_ms_std': '',
                'naive_ms_tmin': '', 'naive_ms_tmax': '',
                'scc_arc_ms_min': round(scc_min, 3),
                'scc_arc_ms_median': round(scc_med, 3),
                'scc_arc_ms_std': round(scc_std, 3),
                'scc_arc_ms_tmin': round(scc_tmin, 3),
                'scc_arc_ms_tmax': round(scc_tmax, 3),
            })
            print(f"  {name} k={k:>4}: |V|={nv:>5} |P_ps|={ps_nodes:>4} "
                  f"enum=(skip) scc={scc_med:>.2f}ms")

    return rows


def run_random_family(sizes: list[int], seeds_per_k=5,
                      ref_limit_ms=10000) -> list[dict]:
    """Run the random family.  For each k, the first seeds_per_k seeds that
    give a graph with disjoint cycles are used, and each row reports means
    over these graphs (see README.org for the columns)."""
    rows = []
    skip_enum = False
    base_seed = 1000

    for k in sizes:
        scc_mins, scc_meds = [], []
        enum_mins, enum_meds = [], []
        all_nv, all_ne, all_ps_n, all_ps_e, all_wit = [], [], [], [], []
        valid_seeds = 0

        for s in range(seeds_per_k * 3):
            seed = base_seed + k * 100 + s
            result = make_random(seed, k)
            if result is None:
                continue

            g, root = result
            ac = P_ac(g, root)
            nv, ne = len(ac.nodes), len(ac.edges)

            scc_min, scc_med, _, _, _ = time_fn(P_ps_scc, g, root)
            scc_mins.append(scc_min)
            scc_meds.append(scc_med)

            ptime_out = P_ps_scc(g, root)
            all_nv.append(nv)
            all_ne.append(ne)
            all_ps_n.append(len(ptime_out.nodes))
            all_ps_e.append(len(ptime_out.edges))

            if not skip_enum:
                enum_min, enum_med, _, _, _ = time_fn(P_ps_enumeration, g, root)
                enum_mins.append(enum_min)
                enum_meds.append(enum_med)

                ref_out = P_ps_enumeration(g, root)
                assert set(ref_out.edges.keys()) == set(ptime_out.edges.keys()), \
                    f"random k={k} seed={seed}: edge mismatch"

                n_wit = count_witnesses(g, root)
                all_wit.append(n_wit)

            valid_seeds += 1
            if valid_seeds >= seeds_per_k:
                break

        if not scc_meds:
            continue

        avg = lambda lst: sum(lst) / len(lst) if lst else 0

        row = {
            'k': k,
            'nodes': round(avg(all_nv)),
            'edges': round(avg(all_ne)),
            'pu_nodes': round(avg(all_ps_n)),
            'pu_edges': round(avg(all_ps_e)),
            'witnesses': round(avg(all_wit)) if all_wit else '',
            'scc_arc_ms_min': round(avg(scc_mins), 3),
            'scc_arc_ms_median': round(avg(scc_meds), 3),
            'scc_arc_ms_std': round(statistics.stdev(scc_meds), 3) if len(scc_meds) > 1 else 0,
            'scc_arc_ms_tmin': round(avg(scc_mins), 3),
            'scc_arc_ms_tmax': round(max(scc_meds), 3) if scc_meds else 0,
        }

        if enum_meds:
            row['naive_ms_min'] = round(avg(enum_mins), 3)
            row['naive_ms_median'] = round(avg(enum_meds), 3)
            row['naive_ms_std'] = round(statistics.stdev(enum_meds), 3) if len(enum_meds) > 1 else 0
            row['naive_ms_tmin'] = round(avg(enum_mins), 3)
            row['naive_ms_tmax'] = round(max(enum_meds), 3) if enum_meds else 0
            speedup = avg(enum_meds) / avg(scc_meds) if avg(scc_meds) > 0.001 else 0
            print(f"  random k={k:>4}: |V|~{row['nodes']:>5} "
                  f"W~{row['witnesses']:>8} enum~{avg(enum_meds):>8.2f}ms "
                  f"scc~{avg(scc_meds):>.2f}ms ({speedup:.0f}x) "
                  f"[{valid_seeds} seeds]")
            if avg(enum_meds) > ref_limit_ms:
                skip_enum = True
        else:
            row['naive_ms_min'] = ''
            row['naive_ms_median'] = ''
            row['naive_ms_std'] = ''
            row['naive_ms_tmin'] = ''
            row['naive_ms_tmax'] = ''
            print(f"  random k={k:>4}: |V|~{row['nodes']:>5} "
                  f"enum=(skip) scc~{avg(scc_meds):>.2f}ms "
                  f"[{valid_seeds} seeds]")

        rows.append(row)

    return rows


def write_csv(filename: str, rows: list[dict]):
    if not rows:
        return
    with open(filename, 'w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=CSV_FIELDS)
        writer.writeheader()
        writer.writerows(rows)


# ---------- Main ----------

def main():
    here = os.path.dirname(os.path.abspath(__file__))

    print("=" * 65)
    print("  Benchmark: witness enumeration (enum) vs. SCC-based algorithm (scc)")
    print("=" * 65)

    print("\n[1/4] Wide: k parallel 4-cycles (witnesses = 2^k)")
    wide = run_family("wide", make_wide,
                      [2, 4, 6, 8, 10, 12, 14, 16, 18, 20, 22, 24, 26, 28, 30])
    write_csv(os.path.join(here, 'bench_wide.csv'), wide)

    print("\n[2/4] Deep: chain of k 4-cycles (witnesses = k)")
    deep = run_family("deep", make_deep,
                      [2, 4, 6, 8, 10, 12, 14, 16, 18, 20, 22, 24, 26, 28, 30])
    write_csv(os.path.join(here, 'bench_deep.csv'), deep)

    print("\n[3/4] Fat: single cycle of 2k nodes (witnesses = k)")
    fat = run_family("fat", make_fat,
                     [4, 8, 12, 16, 24, 32, 48, 64, 96, 128, 192, 256, 384, 512])
    write_csv(os.path.join(here, 'bench_fat.csv'), fat)

    print("\n[4/4] Random: k cycles joined by random edges (5 graphs per k)")
    rand = run_random_family([2, 4, 6, 8, 10, 12, 14, 16, 18, 20, 22, 24, 26, 28, 30])
    write_csv(os.path.join(here, 'bench_random.csv'), rand)

    print(f"\nCSV files written to: {here}")


if __name__ == '__main__':
    main()

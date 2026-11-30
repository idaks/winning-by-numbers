# Winning by Numbers — code and data

Code and data for the paper

> S. Bowers, M. Caminada, and B. Ludäscher. *Winning by Numbers: Connecting Strong Admissibility
> in Argumentation to Optimal Play and Positional Strategies.* International Journal of
> Approximate Reasoning (under review).

Repository: https://github.com/idaks/winning-by-numbers.

It contains:
- the two algorithms for **positional provenance** compared in Sect. 5.4: the witness-enumeration
  algorithm (Fig. 6) and the linear-time SCC-based algorithm for graphs with disjoint
  cycles (Fig. 8, Thm. 5.18);
- the **benchmark generator**, the measured data, and the plotting scripts for Fig. 10;
- **brute-force checks** that test the paper's examples and results on small instances.

The checks are evidence, not proofs. They enumerate small instances exhaustively, or sample
random ones, and compare a claim of the paper against an independent oracle.

## Layout

| Directory | What it is |
|-----------|------------|
| `python/` | The Python code, tests, examples, benchmarks, and checks described below |
| `LICENSE`, `LICENSE-DATA` | MIT for the code; CC BY 4.0 for the data (see below) |
| `CITATION.cff`, `.zenodo.json` | Citation metadata for GitHub and Zenodo |

## Requirements

Python 3.10 or later. The algorithms, benchmarks, and checks need only the standard library;
the example loader (`python/examples/loader.py`, used by `python/tests/test_examples.py`) needs
PyYAML. Plotting needs gnuplot 5 or later. Tested with Python 3.11 on macOS.

## Quick start

```bash
cd python
python3 -m unittest discover tests          # 24 tests, well under a second
python3 tests/fuzz_scc.py                    # SCC-based vs. witness enumeration, 400 random graphs

cd evaluation
python3 run_benchmarks.py                    # regenerates bench_*.csv (about 9 min; see evaluation/README.org)
gnuplot plot_random.gp                        # likewise plot_deep, plot_wide, plot_fat
```

`run_benchmarks.py` overwrites the CSV files in `python/evaluation/`. To keep the published data,
run it in a copy. It imports the three modules in `python/`.

The checks in `python/verification/` are standalone scripts, run from that directory:

```bash
cd python/verification
python3 enumeration_check.py
python3 ex29_examples.py
```

## Contents

Paths are relative to `python/`.

| Path | What it is | Paper |
|------|------------|-------|
| `provenance.py` | Base module, written directly from the definitions: solving a game (values and remoteness), edge types, potential, actual, and primary provenance, and positional provenance by brute force | Sects. 3–5 |
| `positional_prov_enumeration.py` | Witness-enumeration algorithm: positional provenance as the union of all witnesses, by recursive enumeration | Fig. 6 |
| `positional_prov_scc.py` | SCC-based algorithm, linear time when the cycles of P_ac are disjoint | Fig. 8, Thm. 5.18 |
| `tests/` | Unit tests, and a fuzz test of the SCC-based algorithm against witness enumeration (`tests/fuzz_scc.py`) | — |
| `examples/` | Small games as YAML files, with a loader; `TRICKY-CASES.org` explains the hard cases | Figs. 2a, 12a, 13a, and further examples |
| `evaluation/` | Benchmark generator, CSV data, gnuplot scripts; see its README | Sect. 5.4, Fig. 10 |
| `verification/` | Brute-force checks of definitions, theorems, and examples; see its README | Sects. 2, 3, 5, and 6 |

Two facts about Fig. 10 (cf. Sect. 5.4):
- The times cover the whole computation from the game graph, including solving the game and
  computing P_ac, for both algorithms.
- The timed witness-enumeration implementation includes the consistency filter at lost nodes
  (the last step of Fig. 6), and the benchmark asserts that both algorithms return the same
  provenance edge sets on every instance timed by both.

### What the checks in `python/verification/` cover (selection)

| Script | Checks | Paper |
|--------|--------|-------|
| `ex29_examples.py` | The running example of Sect. 2 on the AF of Fig. 1(a): every number and claim of the example | Example 2, Prop. 2.3 |
| `fig2c_examples.py` | Labelings and min-max numbers on the AF of Fig. 2(c), and MM = R + 1 on it | Defs. 2.5, 2.6, Prop. 2.3, Thm. 3.7 |
| `np_reduction.py` | The reduction behind NP-hardness, built as described in the proof | Lemma 5.10 |
| `enumeration_check.py` | Witness enumeration returns the union of all witnesses | Fig. 6 |
| `scc_algorithm_check.py` | The SCC-based algorithm, transcribed line by line as printed | Fig. 8 |
| `sa_explanation_check.py`, `witness_check.py`, `witness_construction.py` | AF witnesses are the minimal strongly admissible explanations | Defs. 6.3, 6.5, Thm. 6.3 |
| `minimal_sa_sets_check.py` | Minimal strongly admissible sets vs. the in-sets of witnesses | Prop. 6.7 |
| `gdg_vs_witness.py` | Grounded Discussion Game runs vs. AF witnesses, on random AFs | Prop. 6.9 |

`python/verification/README.org` lists all scripts with their results.

## License and citation

The code (all source files) is licensed under the MIT License; see
[`LICENSE`](LICENSE). The data (the benchmark CSV files, the plots, and the example
fixtures in `python/examples/`) are licensed under the Creative Commons Attribution 4.0
International License (CC BY 4.0); see [`LICENSE-DATA`](LICENSE-DATA).

If you use this code or data, please cite the paper above; [`CITATION.cff`](CITATION.cff) gives
the citation metadata.

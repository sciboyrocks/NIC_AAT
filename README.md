# NIC_AAT: Comparative Analysis of Social Spider Optimization and Harmony Search

Alternative Assessment Tool (AAT) for *Nature Inspired Computing* (24AM5PCNIC), Department of Machine Learning, B.M.S. College of Engineering, Academic Year 2026-2027.

The project compares two nature-inspired optimisers on standard continuous benchmark functions:

- **Social Spider Optimization (SSO)**, after Cuevas et al. (2013), which imitates social spiders communicating through vibrations on a shared web.
- **Harmony Search (HS)**, after Geem, Kim and Loganathan (2001), which imitates musicians improvising a harmony from memory.

A random-search baseline with the same budget is included as a reference.

## Main result

Each algorithm was run 30 times per function with a budget of 10,000 function evaluations (seeds 2026 to 2055).

| Setting | Result |
|---|---|
| D = 10 (main study) | HS has the lower mean final error on all five functions, each difference significant (two-sided Mann–Whitney U, p < 0.001). |
| D = 30 (sensitivity check, added after the D = 10 results) | SSO has the lower mean error on four of five functions. HS remains better on Rastrigin. |
| Random search | Both algorithms are far better than random search on every function at both dimensions. |

The verdict depends on dimension. The D = 30 run was added after the D = 10 results had been seen, so it is a sensitivity check rather than a pre-planned test.

## Repository contents

| Path | Purpose |
|---|---|
| `sso_vs_hs_simulation.py` | Main simulation: benchmark functions, SSO and HS implementations, experiment runner, tables, convergence and box plots, and the 2-D Rastrigin visualisation. |
| `extra_checks.py` | Records exact evaluation counts and runs the random-search baseline. |
| `make_figures.py` | Runtime and dimension-sensitivity figures. |
| `test_sim.py` | Python checks: benchmark optima, bounds, budget, best-value consistency, curve monotonicity, reproducibility. |
| `step_by_step.html` | Interactive step-by-step viewer for both algorithms on the 2-D Rastrigin landscape (single file, runs in a browser). |
| `test_js.js` | Node checks for the viewer's algorithm engines. |
| `build_deck.py` | Builds the comparison slides. |
| `SSO_vs_HS_Comparative_Analysis.pptx` | Comparison slides. |
| `results/` | D = 10 results: `summary.csv`, `raw_results.json`, `extra_checks.csv`, convergence and box plots, landscape snapshots and GIF, runtime and sensitivity figures. |
| `results_d30/` | D = 30 results, same layout. |

## Requirements

- Python 3.14 (tested with 3.14.10)
- NumPy 2.5.5, SciPy 1.18.1, Matplotlib 3.11.2, python-pptx 1.0.2
- Node.js (for `test_js.js` only)

Tested on macOS (Apple M4, arm64). Run times in the results are specific to that machine.

Install the Python packages in a virtual environment:

```bash
python3 -m venv .venv
.venv/bin/pip install numpy==2.5.5 scipy==1.18.1 matplotlib==3.11.2 python-pptx==1.0.2
```

## How to reproduce

Run these from the repository root, using the virtual environment's Python:

```bash
.venv/bin/python sso_vs_hs_simulation.py --runs 30 --dim 10                     # main results -> results/
.venv/bin/python sso_vs_hs_simulation.py --runs 30 --dim 30 --out results_d30   # sensitivity -> results_d30/
.venv/bin/python extra_checks.py                                                # evaluation counts and random baseline
.venv/bin/python make_figures.py                                                # runtime and sensitivity figures
.venv/bin/python build_deck.py                                                  # slides
.venv/bin/python test_sim.py                                                    # Python checks, all should print PASS
node test_js.js                                                                 # viewer checks, all should print PASS
```

Open `step_by_step.html` in any modern browser to step through a run of each algorithm.

The simulation is deterministic for a given seed, so re-running it reproduces the saved results.

## Implementation notes

- **Budget.** Every objective call is counted. HS uses exactly 10,000 evaluations per run. SSO stops when a full iteration of 30 spiders no longer fits in the budget, so it uses between 9,973 and 10,000 evaluations.
- **Fair start.** For a given seed, SSO and HS draw their first random population from the same generator, so they start from the same initial positions.
- **Statistics.** Final errors are compared with a two-sided Mann–Whitney U test (SciPy), because final errors are not normally distributed. The success threshold is a final error below 0.01, with the optimum at 0.
- **SSO is a re-implementation.** It follows the published description. Some details are our own choices, including the vibration scale (median pairwise distance), the step size (10% of the range, not reduced over time) and the male and mating rules. Neither algorithm was tuned.
- **Viewer and Python differ slightly.** The step-by-step viewer is a separate JavaScript implementation with a different order of random draws, so its numbers do not match the Python results exactly. The logic is the same.

## Limitations

- Five synthetic benchmark functions, at two dimensions (10 and 30) and one budget (10,000 evaluations).
- Thirty runs per setting.
- No parameter tuning for either algorithm.
- The D = 30 check was added after seeing the D = 10 results.

## Team

- Samrudh Raikote
- Sudhansu Rauniyar
- Phalguni GR

## References

- Cuevas, E., Cienfuegos, M., Zaldívar, D., & Pérez-Cisneros, M. (2013). A swarm optimization algorithm inspired in the behavior of the social-spider. *Expert Systems with Applications*, 40(16), 6374–6384.
- Geem, Z. W., Kim, J. H., & Loganathan, G. V. (2001). A new heuristic optimization algorithm: Harmony search. *Simulation*, 76(2), 60–68.
- Jamil, M., & Yang, X.-S. (2013). A literature survey of benchmark functions for global optimisation problems. *International Journal of Mathematical Modelling and Numerical Optimisation*, 4(2), 150–194.
- Mann, H. B., & Whitney, D. R. (1947). On a test of whether one of two random variables is stochastically larger than the other. *The Annals of Mathematical Statistics*, 18(1), 50–60.

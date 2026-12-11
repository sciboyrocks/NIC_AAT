"""Extra evidence for the AAT report:
 (1) exact number of function evaluations each algorithm used per run;
 (2) a random-search baseline with the same budget and seeds.
Outputs: results/extra_checks.csv and results_d30/extra_checks.csv"""
import csv, os, sys
import numpy as np
from scipy.stats import mannwhitneyu
import sso_vs_hs_simulation as S

def random_search(f, lo, hi, dim, budget, rng):
    best = np.inf
    for _ in range(budget):
        best = min(best, f(lo + rng.random(dim) * (hi - lo)))
    return best

def run(dim, budget=10000, runs=30, seed=2026, out=None):
    rows = []
    evals_info = {}
    for bname, (f0, lo, hi) in S.BENCHMARKS.items():
        res = {}
        for algo_name, algo in [("SSO", S.social_spider), ("HS", S.harmony_search), ("Random", random_search)]:
            finals, used = [], []
            for r in range(runs):
                count = [0]
                def f(x, f0=f0):
                    count[0] += 1
                    return f0(x)
                rng = np.random.default_rng(seed + r)
                if algo_name == "Random":
                    best = algo(f, lo, hi, dim, budget, rng)
                else:
                    best, _ = algo(f, lo, hi, dim, budget, rng)
                finals.append(best); used.append(count[0])
            res[algo_name] = np.array(finals)
            evals_info[(bname, algo_name)] = (min(used), int(np.mean(used)), max(used))
        for algo_name in ["SSO", "HS", "Random"]:
            a = res[algo_name]
            p_vs_random = mannwhitneyu(a, res["Random"]).pvalue if algo_name != "Random" else float("nan")
            rows.append(dict(dim=dim, function=bname, algorithm=algo_name,
                             mean=f"{a.mean():.6e}", median=f"{np.median(a):.6e}", std=f"{a.std(ddof=1):.6e}",
                             p_vs_random=("" if algo_name == "Random" else f"{p_vs_random:.3g}"),
                             evals_min=evals_info[(bname, algo_name)][0],
                             evals_mean=evals_info[(bname, algo_name)][1],
                             evals_max=evals_info[(bname, algo_name)][2]))
        print(f"D={dim} {bname}: SSO evals {evals_info[(bname,'SSO')]}  HS {evals_info[(bname,'HS')]}  "
              f"Random mean {res['Random'].mean():.3e}", flush=True)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader(); w.writerows(rows)
    print("wrote", out)

if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    run(10, out=os.path.join(here, "results", "extra_checks.csv"))
    run(30, out=os.path.join(here, "results_d30", "extra_checks.csv"))

"""Extra report figures: runtime comparison and sensitivity to dimension (D=10 vs D=30)."""
import csv, os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
F = ["Sphere", "Rastrigin", "Rosenbrock", "Ackley", "Griewank"]
COL = {"SSO": "#e4572e", "HS": "#2e86ab", "Random": "#8a95a3"}

def load(folder):
    summ, extra = {}, {}
    with open(os.path.join(folder, "summary.csv"), newline="") as fh:
        for r in csv.DictReader(fh):
            summ[(r["function"], r["algorithm"])] = r
    with open(os.path.join(folder, "extra_checks.csv"), newline="") as fh:
        for r in csv.DictReader(fh):
            extra[(r["function"], r["algorithm"])] = r
    return summ, extra

s10, e10 = load(os.path.join(HERE, "results"))
s30, e30 = load(os.path.join(HERE, "results_d30"))

# 1. runtime (both dimensions, mean seconds per run)
fig, axes = plt.subplots(1, 2, figsize=(12, 4.8), sharey=True)
for ax, (title, s) in zip(axes, [("D = 10", s10), ("D = 30", s30)]):
    x = np.arange(len(F)); w = 0.38
    for k, algo in enumerate(["SSO", "HS"]):
        vals = [float(s[(f, algo)]["mean_time_s"]) for f in F]
        bars = ax.bar(x + (k - 0.5) * w, vals, w, color=COL[algo], label=algo)
        for b, v in zip(bars, vals):
            ax.text(b.get_x() + b.get_width() / 2, v, f"{v:.2f}", ha="center", va="bottom", fontsize=8)
    ax.set_xticks(x); ax.set_xticklabels(F)
    ax.set_title(f"{title}, budget 10,000 evaluations")
    ax.set_ylabel("mean run time per run (seconds)")
    ax.grid(axis="y", alpha=0.3); ax.legend()
fig.suptitle("Computational cost: mean wall-clock time per independent run (30 runs)", fontsize=13)
fig.tight_layout()
fig.savefig(os.path.join(HERE, "results", "runtime.png"), dpi=150)
plt.close(fig)

# 2. sensitivity to dimension: mean final error, D=10 vs D=30, log scale, with random baseline
fig, axes = plt.subplots(1, 5, figsize=(16, 4.6))
for ax, f in zip(axes, F):
    labels = ["SSO", "HS", "Random"]
    x = np.arange(2); w = 0.26
    for k, algo in enumerate(labels):
        m10 = float(e10[(f, algo)]["mean"]) if algo == "Random" else float(s10[(f, algo)]["mean"])
        m30 = float(e30[(f, algo)]["mean"]) if algo == "Random" else float(s30[(f, algo)]["mean"])
        vals = [max(m10, 1e-12), max(m30, 1e-12)]
        bars = ax.bar(x + (k - 1) * w, vals, w, color=COL[algo], label=algo)
    ax.set_yscale("log")
    ax.set_xticks(x); ax.set_xticklabels(["D = 10", "D = 30"])
    ax.set_title(f)
    ax.grid(axis="y", alpha=0.3, which="both")
axes[0].set_ylabel("mean final error (log scale, lower is better)")
fig.suptitle("Sensitivity to dimension: mean final error of SSO, HS and random search (10,000 evaluations, 30 runs)", fontsize=12)
handles, labels = axes[0].get_legend_handles_labels()
fig.legend(handles, labels, loc="upper center", ncol=3, fontsize=10, bbox_to_anchor=(0.5, 0.93))
fig.tight_layout(rect=(0, 0, 1, 0.9))
fig.savefig(os.path.join(HERE, "results", "dimension_sensitivity.png"), dpi=150)
plt.close(fig)
print("figures written")

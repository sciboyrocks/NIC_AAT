#!/usr/bin/env python3
"""
Comparative simulation: Social Spider Optimization (SSO) vs Harmony Search (HS).

Both algorithms minimise standard continuous benchmark functions under the
SAME budget of function evaluations, with the same number of independent runs,
so the comparison is fair.

Outputs (written to ./results next to this script):
    summary.csv                 per-function statistics + Mann-Whitney p-value
    raw_results.json            final error and run time of every run
    convergence.png             median best-so-far error vs evaluations (IQR band)
    boxplot.png                 distribution of final errors over all runs
    landscape_snapshots.png     2-D search snapshots (Rastrigin) for both algorithms
    landscape.gif               animated 2-D search (both algorithms side by side)

Usage:
    python sso_vs_hs_simulation.py                  # defaults: 30 runs, D=10, 10000 evals
    python sso_vs_hs_simulation.py --runs 10        # quicker run
"""
import argparse
import csv
import json
import os
import time

import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation, PillowWriter

try:
    from scipy.stats import mannwhitneyu
except ImportError:  # p-values are optional
    mannwhitneyu = None

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "results")   # overridden by --out

SUCCESS_THRESHOLD = 1e-2   # a run "succeeds" if it ends within 0.01 of the optimum (f* = 0)
COL = {"SSO": "#e4572e", "HS": "#2e86ab"}


# --------------------------------------------------------------------------
# Benchmark functions (global minimum f* = 0)
# --------------------------------------------------------------------------
def sphere(x):
    return float(np.sum(x ** 2))


def rastrigin(x):
    return float(10 * x.size + np.sum(x ** 2 - 10 * np.cos(2 * np.pi * x)))


def rosenbrock(x):
    return float(np.sum(100.0 * (x[1:] - x[:-1] ** 2) ** 2 + (1 - x[:-1]) ** 2))


def ackley(x):
    n = x.size
    return float(-20 * np.exp(-0.2 * np.sqrt(np.sum(x ** 2) / n))
                 - np.exp(np.sum(np.cos(2 * np.pi * x)) / n) + 20 + np.e)


def griewank(x):
    i = np.arange(1, x.size + 1)
    return float(1 + np.sum(x ** 2) / 4000.0 - np.prod(np.cos(x / np.sqrt(i))))


BENCHMARKS = {
    "Sphere":     (sphere,     -5.12,   5.12),
    "Rastrigin":  (rastrigin,  -5.12,   5.12),
    "Rosenbrock": (rosenbrock, -2.048,  2.048),
    "Ackley":     (ackley,     -32.0,   32.0),
    "Griewank":   (griewank,   -600.0,  600.0),
}


# --------------------------------------------------------------------------
# Social Spider Optimization (Cuevas et al., 2013) - minimisation
# --------------------------------------------------------------------------
def social_spider(f, lo, hi, dim, budget, rng, n=30, trace=None, snap_every=None):
    """
    Spiders carry a gender (female / male). Each spider's weight comes from its
    fitness, and spiders 'feel' each other's vibrations that decay with distance.
      * Females move toward a stronger neighbour and toward the global best,
        or perform a random walk (probability 0.3).
      * Dominant males (weight above the male median) move toward the nearest
        female; non-dominant males move toward the weighted male centre.
      * Mating: every dominant male combines its weight with the females inside
        a radius r = span/2; the offspring replaces the worst spider if better.
    """
    span = hi - lo
    X = lo + rng.random((n, dim)) * span
    F = np.array([f(x) for x in X])
    evals = n
    n_f = int(np.floor((0.9 - 0.25 * rng.random()) * n))      # 65%-90% females
    female = np.zeros(n, dtype=bool)
    female[rng.permutation(n)[:n_f]] = True

    best_f = float(F.min())
    best_x = X[int(np.argmin(F))].copy()
    curve = [(evals, best_f)]
    next_snap = snap_every
    if trace is not None:
        trace.append(dict(evals=evals, X=X.copy(), female=female.copy(), best=best_x.copy()))
        next_snap += snap_every

    while evals + n <= budget:
        # ---- fitness -> weight in [0,1] (1 = best) -------------------------
        I = (F.max() - F + 1e-12) / (F.max() - F.min() + 1e-12)
        g = int(np.argmin(F))
        D = np.linalg.norm(X[:, None, :] - X[None, :, :], axis=2)
        sigma = np.median(D[D > 0]) + 1e-12
        VIB = I[None, :] * np.exp(-(D / sigma) ** 2)            # VIB[i,j]: i feels j
        np.fill_diagonal(VIB, 0.0)

        males = np.where(~female)[0]
        females = np.where(female)[0]
        med = np.median(I[males]) if males.size else 0.0
        step = 0.1 * span
        Xn = X.copy()

        # ---- movement phase ----------------------------------------------
        for i in range(n):
            if female[i]:
                stronger = np.where(I > I[i])[0]
                s = stronger[np.argmin(D[i, stronger])] if stronger.size else g
                if rng.random() < 0.7:
                    a, b, d = rng.random(3)
                    Xn[i] = (X[i]
                             + a * VIB[i, s] * (X[s] - X[i])
                             + b * VIB[i, g] * (X[g] - X[i])
                             + d * (rng.random(dim) - 0.5) * step)
                else:                                            # random walk
                    Xn[i] = X[i] + rng.random() * (rng.random(dim) - 0.5) * step
            else:
                if I[i] > med and females.size:                  # dominant male
                    c = females[np.argmin(D[i, females])]
                    Xn[i] = (X[i] + rng.random() * VIB[i, c] * (X[c] - X[i])
                             + rng.random() * (rng.random(dim) - 0.5) * step)
                elif males.size:                                 # non-dominant male
                    w = I[males]
                    centre = (w[:, None] * X[males]).sum(0) / (w.sum() + 1e-12)
                    Xn[i] = (X[i] + rng.random() * (centre - X[i])
                             + rng.random() * (rng.random(dim) - 0.5) * step)

        X = np.clip(Xn, lo, hi)
        F = np.array([f(x) for x in X])
        evals += n

        # ---- mating phase -------------------------------------------------
        Ifit = (F.max() - F + 1e-12) / (F.max() - F.min() + 1e-12)
        r = span / 2.0                                           # = sum(ub-lb)/(2*dim)
        males = np.where(~female)[0]
        females = np.where(female)[0]
        if males.size and females.size:
            med = np.median(Ifit[males])
            for m in males[Ifit[males] > med]:
                if evals + 1 > budget:
                    break
                near = females[np.linalg.norm(X[females] - X[m], axis=1) < r]
                if near.size == 0:
                    continue
                idx = np.concatenate(([m], near))
                w = Ifit[idx]
                child = np.clip((w[:, None] * X[idx]).sum(0) / (w.sum() + 1e-12), lo, hi)
                fc = f(child)
                evals += 1
                worst = int(np.argmax(F))
                if fc < F[worst]:
                    X[worst] = child
                    F[worst] = fc

        # ---- bookkeeping --------------------------------------------------
        g = int(np.argmin(F))
        if F[g] < best_f:
            best_f, best_x = float(F[g]), X[g].copy()
        curve.append((evals, best_f))
        if trace is not None and evals >= next_snap:
            trace.append(dict(evals=evals, X=X.copy(), female=female.copy(), best=best_x.copy()))
            next_snap += snap_every

    return best_f, curve


# --------------------------------------------------------------------------
# Harmony Search (Geem, Kim & Loganathan, 2001) - minimisation
# --------------------------------------------------------------------------
def harmony_search(f, lo, hi, dim, budget, rng, hms=30, hmcr=0.9, par=0.3,
                   bw_frac=0.01, trace=None, snap_every=None):
    """
    Harmony memory (HM) holds `hms` candidate solutions. Each new harmony is built
    dimension by dimension:
      * with prob HMCR take the value from a random memory vector, and with prob
        PAR pitch-adjust it by up to +/- bandwidth;
      * otherwise pick a random value in the bounds.
    The new harmony replaces the worst memory vector if it is better.
    """
    span = hi - lo
    bw = bw_frac * span
    HM = lo + rng.random((hms, dim)) * span
    HF = np.array([f(x) for x in HM])
    evals = hms
    bi = int(np.argmin(HF))
    best_f, best_x = float(HF[bi]), HM[bi].copy()
    curve = [(evals, best_f)]
    next_snap = snap_every
    if trace is not None:
        trace.append(dict(evals=evals, X=HM.copy(), female=None, best=best_x.copy()))
        next_snap += snap_every

    cols = np.arange(dim)
    while evals < budget:
        use_mem = rng.random(dim) < hmcr
        mem_vals = HM[rng.integers(0, hms, dim), cols]
        new = np.where(use_mem, mem_vals, lo + rng.random(dim) * span)
        pitch = use_mem & (rng.random(dim) < par)
        new = np.where(pitch, new + (2 * rng.random(dim) - 1) * bw, new)
        new = np.clip(new, lo, hi)

        fn = f(new)
        evals += 1
        w = int(np.argmax(HF))
        if fn < HF[w]:
            HM[w], HF[w] = new, fn
        if fn < best_f:
            best_f, best_x = float(fn), new.copy()
        curve.append((evals, best_f))
        if trace is not None and evals >= next_snap:
            trace.append(dict(evals=evals, X=HM.copy(), female=None, best=best_x.copy()))
            next_snap += snap_every

    return best_f, curve


ALGOS = {"SSO": social_spider, "HS": harmony_search}


# --------------------------------------------------------------------------
# Experiment
# --------------------------------------------------------------------------
def curve_on_grid(curve, grid):
    """Step-function value of best-so-far error at each evaluation count in grid."""
    ev = np.array([c[0] for c in curve])
    bf = np.array([c[1] for c in curve])
    idx = np.clip(np.searchsorted(ev, grid, side="right") - 1, 0, None)
    return np.maximum(bf[idx], 1e-16)


def run_experiment(runs, dim, budget, seed):
    grid = np.linspace(0, budget, 200)
    raw, stats, curves = {}, {}, {}
    for bname, (f, lo, hi) in BENCHMARKS.items():
        raw[bname], stats[bname], curves[bname] = {}, {}, {}
        for an, algo in ALGOS.items():
            finals, times, grids = [], [], []
            for r in range(runs):
                rng = np.random.default_rng(seed + r)          # same seed sequence for both
                t0 = time.perf_counter()
                best, curve = algo(f, lo, hi, dim, budget, rng)
                times.append(time.perf_counter() - t0)
                finals.append(best)
                grids.append(curve_on_grid(curve, grid))
            finals = np.array(finals)
            raw[bname][an] = {"final_error": finals.tolist(), "time_s": times}
            curves[bname][an] = np.array(grids)
            stats[bname][an] = dict(
                mean=float(finals.mean()), std=float(finals.std(ddof=1)),
                median=float(np.median(finals)), best=float(finals.min()),
                worst=float(finals.max()),
                success=float(np.mean(finals < SUCCESS_THRESHOLD) * 100),
                time=float(np.mean(times)),
            )
            print(f"  {bname:<10} {an:<4} mean={stats[bname][an]['mean']:.4e} "
                  f"median={stats[bname][an]['median']:.4e} "
                  f"success={stats[bname][an]['success']:.0f}%  "
                  f"time={stats[bname][an]['time']:.2f}s", flush=True)
        if mannwhitneyu is not None:
            p = mannwhitneyu(raw[bname]["SSO"]["final_error"],
                             raw[bname]["HS"]["final_error"]).pvalue
        else:
            p = float("nan")
        stats[bname]["p_value"] = float(p)
    return raw, stats, curves, grid


def save_tables(raw, stats):
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "raw_results.json"), "w") as fh:
        json.dump(raw, fh, indent=1)
    cols = ["function", "algorithm", "mean", "std", "median", "best", "worst",
            "success_%", "mean_time_s", "p_value_SSO_vs_HS"]
    with open(os.path.join(OUT, "summary.csv"), "w", newline="") as fh:
        wr = csv.writer(fh)
        wr.writerow(cols)
        for bname in BENCHMARKS:
            for an in ALGOS:
                s = stats[bname][an]
                wr.writerow([bname, an, f"{s['mean']:.6e}", f"{s['std']:.6e}",
                             f"{s['median']:.6e}", f"{s['best']:.6e}", f"{s['worst']:.6e}",
                             f"{s['success']:.1f}", f"{s['time']:.3f}",
                             f"{stats[bname]['p_value']:.4g}" if an == "SSO" else ""])


def plot_convergence(curves, grid, budget, dim):
    fig, axes = plt.subplots(2, 3, figsize=(15, 8.5))
    axes = axes.ravel()
    for ax, (bname) in zip(axes, BENCHMARKS):
        for an in ALGOS:
            g = curves[bname][an]
            med = np.median(g, axis=0)
            q1, q3 = np.percentile(g, [25, 75], axis=0)
            ax.plot(grid, med, color=COL[an], lw=2, label=an)
            ax.fill_between(grid, q1, q3, color=COL[an], alpha=0.18)
        ax.set_yscale("log")
        ax.set_title(f"{bname} ({dim}-D)")
        ax.set_xlabel("function evaluations")
        ax.set_ylabel("best-so-far error (log)")
        ax.grid(alpha=0.3, which="both")
        ax.legend()
    axes[-1].axis("off")
    axes[-1].text(0.02, 0.6,
                  "Median best-so-far error over runs.\nShaded band = 25th-75th percentile.\n"
                  f"Budget = {budget} evaluations for both algorithms.",
                  fontsize=11, va="center")
    fig.suptitle("Convergence: Social Spider Optimization vs Harmony Search", fontsize=14)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "convergence.png"), dpi=150)
    plt.close(fig)


def plot_boxplots(raw):
    fig, axes = plt.subplots(1, 5, figsize=(18, 5))
    for ax, bname in zip(axes, BENCHMARKS):
        data = [np.maximum(raw[bname][a]["final_error"], 1e-16) for a in ALGOS]
        bp = ax.boxplot(data, patch_artist=True, tick_labels=list(ALGOS))
        for patch, an in zip(bp["boxes"], ALGOS):
            patch.set_facecolor(COL[an])
            patch.set_alpha(0.5)
        ax.set_yscale("log")
        ax.set_title(bname)
        ax.grid(alpha=0.3, axis="y")
    axes[0].set_ylabel("final error (log)")
    fig.suptitle("Distribution of final errors over all runs", fontsize=14)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "boxplot.png"), dpi=150)
    plt.close(fig)


# --------------------------------------------------------------------------
# 2-D visual simulation on Rastrigin (many local optima - a hard landscape)
# --------------------------------------------------------------------------
def rastrigin_2d_grid(lo, hi, res=220):
    xs = np.linspace(lo, hi, res)
    XX, YY = np.meshgrid(xs, xs)
    ZZ = 20 + XX ** 2 - 10 * np.cos(2 * np.pi * XX) + YY ** 2 - 10 * np.cos(2 * np.pi * YY)
    return XX, YY, ZZ


def draw_panel(ax, XX, YY, ZZ, snap, lo, hi, title, is_sso):
    ax.contourf(XX, YY, ZZ, levels=35, cmap="viridis", alpha=0.9)
    X = snap["X"]
    if is_sso:
        fem = snap["female"]
        ax.scatter(X[fem, 0], X[fem, 1], s=30, c="#ff9f1c", edgecolors="k", lw=0.4,
                   label="female spider", zorder=3)
        ax.scatter(X[~fem, 0], X[~fem, 1], s=30, marker="s", c="#2ec4b6", edgecolors="k",
                   lw=0.4, label="male spider", zorder=3)
    else:
        ax.scatter(X[:, 0], X[:, 1], s=30, c="#ff9f1c", edgecolors="k", lw=0.4,
                   label="harmony memory", zorder=3)
    b = snap["best"]
    ax.scatter([b[0]], [b[1]], marker="*", s=260, c="red", edgecolors="white", zorder=5,
               label="best found")
    ax.set_xlim(lo, hi)
    ax.set_ylim(lo, hi)
    ax.set_title(f"{title}\nevaluations = {snap['evals']}", fontsize=10)
    ax.set_xticks([])
    ax.set_yticks([])


def visualise(seed, budget=1500, snap_every=30):
    f, lo, hi = BENCHMARKS["Rastrigin"]
    trace_s, trace_h = [], []
    social_spider(f, lo, hi, 2, budget, np.random.default_rng(seed),
                  trace=trace_s, snap_every=snap_every)
    harmony_search(f, lo, hi, 2, budget, np.random.default_rng(seed),
                   trace=trace_h, snap_every=snap_every)
    n_frames = min(len(trace_s), len(trace_h))
    XX, YY, ZZ = rastrigin_2d_grid(lo, hi)

    # static snapshot figure
    picks = sorted({0, min(3, n_frames - 1), min(10, n_frames - 1),
                    min(25, n_frames - 1), n_frames - 1})
    fig, axes = plt.subplots(2, len(picks), figsize=(3.2 * len(picks), 7))
    for j, k in enumerate(picks):
        draw_panel(axes[0, j], XX, YY, ZZ, trace_s[k], lo, hi, "Social Spider (SSO)", True)
        draw_panel(axes[1, j], XX, YY, ZZ, trace_h[k], lo, hi, "Harmony Search (HS)", False)
    axes[0, 0].legend(loc="upper left", fontsize=7)
    axes[1, 0].legend(loc="upper left", fontsize=7)
    fig.suptitle("2-D simulation on the Rastrigin landscape (same seed, same budget)", fontsize=13)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "landscape_snapshots.png"), dpi=150)
    plt.close(fig)

    # animation
    fig, axes = plt.subplots(1, 2, figsize=(9.5, 4.8))

    def update(k):
        for ax, tr, t, s in ((axes[0], trace_s, "Social Spider (SSO)", True),
                             (axes[1], trace_h, "Harmony Search (HS)", False)):
            ax.clear()
            draw_panel(ax, XX, YY, ZZ, tr[k], lo, hi, t, s)
        return []

    anim = FuncAnimation(fig, update, frames=n_frames, interval=150)
    anim.save(os.path.join(OUT, "landscape.gif"), writer=PillowWriter(fps=6))
    plt.close(fig)


def print_table(stats):
    print("\n" + "=" * 92)
    print(f"{'Function':<12}{'Algo':<6}{'Mean error':>14}{'Median':>14}{'Best':>12}"
          f"{'Success %':>11}{'Time (s)':>10}{'p-value':>10}")
    print("-" * 92)
    for bname in BENCHMARKS:
        for an in ALGOS:
            s = stats[bname][an]
            p = f"{stats[bname]['p_value']:.3g}" if an == "SSO" else ""
            print(f"{bname:<12}{an:<6}{s['mean']:>14.4e}{s['median']:>14.4e}{s['best']:>12.3e}"
                  f"{s['success']:>10.0f}%{s['time']:>10.2f}{p:>10}")
    print("=" * 92)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--runs", type=int, default=30, help="independent runs per algorithm per function")
    ap.add_argument("--dim", type=int, default=10, help="problem dimension for the benchmark table")
    ap.add_argument("--budget", type=int, default=10000, help="function evaluations per run")
    ap.add_argument("--seed", type=int, default=2026, help="base random seed")
    ap.add_argument("--out", default=None, help="output folder (default: ./results)")
    args = ap.parse_args()
    global OUT
    if args.out:
        OUT = args.out

    os.makedirs(OUT, exist_ok=True)
    print(f"Running {args.runs} runs x {len(BENCHMARKS)} functions x 2 algorithms "
          f"(D={args.dim}, budget={args.budget})")
    raw, stats, curves, grid = run_experiment(args.runs, args.dim, args.budget, args.seed)
    save_tables(raw, stats)
    plot_convergence(curves, grid, args.budget, args.dim)
    plot_boxplots(raw)
    print("Rendering 2-D visual simulation ...", flush=True)
    visualise(seed=args.seed)
    print_table(stats)
    print(f"\nResults written to: {OUT}")


if __name__ == "__main__":
    main()

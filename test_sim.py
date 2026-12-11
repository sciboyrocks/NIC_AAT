import numpy as np
import sso_vs_hs_simulation as S

fails = []
def check(name, ok, info=""):
    print(("PASS " if ok else "FAIL ") + name + (f"  [{info}]" if info else ""))
    if not ok: fails.append(name)

# 1. benchmark functions: value at known optimum
for name, (f, lo, hi) in S.BENCHMARKS.items():
    opt = np.ones(10) if name == "Rosenbrock" else np.zeros(10)
    v = f(opt)
    check(f"{name} optimum is ~0", abs(v) < 1e-9, f"f*={v:.2e}")

# 2. wrapped runs: bounds, budget, returned best == min of everything evaluated
for name, (f0, lo, hi) in S.BENCHMARKS.items():
    for algo_name, algo in S.ALGOS.items():
        for seed in range(3):
            seen = []
            budget = 2000
            def f(x, seen=seen, lo=lo, hi=hi):
                assert np.all(x >= lo - 1e-12) and np.all(x <= hi + 1e-12), "out of bounds"
                v = f0(x); seen.append(v); return v
            rng = np.random.default_rng(seed)
            best, curve = algo(f, lo, hi, 10, budget, rng)
            check(f"{name}/{algo_name}/seed{seed} evals<=budget", len(seen) <= budget, f"{len(seen)} evals")
            check(f"{name}/{algo_name}/seed{seed} best==min(evaluated)", abs(best - min(seen)) < 1e-12,
                  f"best={best:.4e} min={min(seen):.4e}")
            ev = [c[1] for c in curve]
            check(f"{name}/{algo_name}/seed{seed} curve non-increasing",
                  all(ev[i+1] <= ev[i] + 1e-15 for i in range(len(ev)-1)))
            if algo_name == "HS":
                check(f"{name}/HS/seed{seed} uses exactly budget", len(seen) == budget, f"{len(seen)}")

# 3. reproducibility
f, lo, hi = S.BENCHMARKS["Rastrigin"]
a = S.social_spider(f, lo, hi, 10, 1000, np.random.default_rng(5))[0]
b = S.social_spider(f, lo, hi, 10, 1000, np.random.default_rng(5))[0]
check("SSO reproducible with same seed", a == b)

print("\nFAILURES:", fails if fails else "none")

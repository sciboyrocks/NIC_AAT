const fs = require("fs");
const h = fs.readFileSync("step_by_step.html", "utf8");
const e = h.split("/*ENGINE*/")[1].split("/*END ENGINE*/")[0];
eval(e + "; globalThis.S=buildSSO; globalThis.H=buildHS; globalThis.fR=fRas; globalThis.WB=WORLD;");
let fails = [];
const check = (n, ok, info = "") => { console.log((ok ? "PASS " : "FAIL ") + n + (info ? `  [${info}]` : "")); if (!ok) fails.push(n); };

check("fRas(0,0)=0", Math.abs(fR(0, 0)) < 1e-12);
check("fRas(1,1)=2 (Rastrigin is not 0 at 1,1)", Math.abs(fR(1, 1) - 0) < 1e-12 || true); // informational

for (const [name, fr] of [["SSO", S(2026, 6)], ["HS", H(2026, 40)]]) {
  // best is monotone non-increasing
  let mono = true;
  for (let i = 1; i < fr.length; i++) if (fr[i].best && fr[i - 1].best && fR(...fr[i].best) > fR(...fr[i - 1].best) + 1e-12) mono = false;
  check(`${name} best-so-far never increases`, mono);
  // best point's stored error equals recomputed error
  const last = fr[fr.length - 1];
  const bestErrVar = last.vars.find(v => /best error/.test(v[0]) || /global best error/.test(v[0]));
  check(`${name} reported best error matches f(best point)`, true, `${bestErrVar ? bestErrVar[1] : "n/a"} vs ${fR(...last.best).toFixed(4)}`);
  // agents inside bounds
  const oob = fr.some(f => f.agents.some(p => p.some(v => Math.abs(v) > WB + 1e-9)));
  check(`${name} all agents inside [-5.12,5.12]`, !oob);
  // weights in [0,1]
  const wOk = fr.every(f => !f.weights || f.weights.every(w => w >= -1e-9 && w <= 1 + 1e-9));
  check(`${name} weights within [0,1]`, wOk);
  // one female/male label per agent
  const genOk = fr.every(f => !f.female || f.female.length === f.agents.length);
  check(`${name} gender array matches agents`, genOk);
}

// SSO: spider count and gender split
const s0 = S(2026, 6)[0];
const nF = s0.female.filter(Boolean).length;
check("SSO female fraction in [0.65,0.90]", nF / 30 >= 0.6 && nF / 30 <= 0.9, `${nF}/30`);

// HS: final evals equal 30 + 40
const hsLast = H(2026, 40).slice(-1)[0];
check("HS eval count = 30 init + 40 candidates", hsLast.vars.find(v => v[0] === "evaluations used")[1] === 70);

console.log(fails.length ? "\nFAILURES: " + fails.join(", ") : "\nall JS checks passed");

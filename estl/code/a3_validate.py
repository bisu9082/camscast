"""A-2: split-half calibration and held-out validation of the running-mean detector.

Reference set: PM series of multi-pollutant stations in the US and Europe (presumed hourly), each with
its synthetic 24-h trailing mean (min 18 of 24 h). For seeds 1..10: locations split 50/50; thresholds
(r24_inc <= a and acf1 >= b) chosen on the calibration half by Youden's J over a grid; sensitivity and
specificity measured on the held-out half with 10,000-bootstrap 95% CIs (resampling locations).
Writes results/a3_validation.json
"""
import json, sys
import numpy as np, pandas as pd

f = pd.read_csv(sys.argv[1])                      # a2b_ref_features.csv: alternating orig/syn rows
f["pair"] = np.arange(len(f)) // 2
A = np.round(np.arange(-0.40, 0.001, 0.02), 2); B = np.round(np.arange(0.90, 0.991, 0.01), 2)
flag = lambda d, a, b: (d.r24_inc <= a) & (d.acf1 >= b)
out = {"n_pairs": int(f.pair.nunique()), "grid": {"r24_inc": A.tolist(), "acf1": B.tolist()}, "seeds": []}
for seed in range(1, 11):
    rng = np.random.default_rng(seed)
    pairs = f.pair.unique(); rng.shuffle(pairs)
    cal, tst = set(pairs[: len(pairs) // 2]), set(pairs[len(pairs) // 2:])
    C, T = f[f.pair.isin(cal)], f[f.pair.isin(tst)]
    best = max(((flag(C[C.kind == "syn"], a, b).mean() + (~flag(C[C.kind == "orig"], a, b)).mean() - 1, a, b)
                for a in A for b in B))
    _, a, b = best
    so, ss = T[T.kind == "orig"], T[T.kind == "syn"]
    spec_v, sens_v = (~flag(so, a, b)).to_numpy(float), flag(ss, a, b).to_numpy(float)
    bs = lambda v: np.percentile(rng.choice(v, (10000, len(v))).mean(axis=1), [2.5, 97.5]).tolist()
    out["seeds"].append(dict(seed=seed, a=float(a), b=float(b), sensitivity=float(sens_v.mean()),
                             sens_ci=bs(sens_v), specificity=float(spec_v.mean()), spec_ci=bs(spec_v),
                             n_test=int(len(so))))
S = out["seeds"]
out["summary"] = dict(sens_mean=float(np.mean([s["sensitivity"] for s in S])),
                      sens_range=[min(s["sensitivity"] for s in S), max(s["sensitivity"] for s in S)],
                      spec_mean=float(np.mean([s["specificity"] for s in S])),
                      spec_range=[min(s["specificity"] for s in S), max(s["specificity"] for s in S)],
                      thresholds=sorted({(s["a"], s["b"]) for s in S}))
json.dump(out, open(sys.argv[2], "w"), indent=1)
print(json.dumps(out["summary"], indent=1)); [print(s) for s in S]

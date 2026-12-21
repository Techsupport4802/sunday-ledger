"""Walk-forward test: before each season from 2019 on, retune the engine on every season before it, then predict that season.
Compared with version 2, which was tuned once on 2010-18. Rule set before running: adopt only if log loss is lower
over 2019+ AND lower in at least 5 of the 8 seasons."""
import time, json
from scipy.optimize import minimize
from model2 import *
d = load2(); b = build(d); S = d.S.values; pl = d.S.notna().values; yr = d.season.values
hfa = b["hfa"]; dq = b["chg"][:, 0] - b["chg"][:, 1]; res = d.result.values.astype(float)
pm = d[["sr_all", "epa_nt_all"]].values @ np.array(PR["play"])
def preds(x):
    K, carry, w, share, sd, cq = x
    s = w * S + (1 - w) * norm.cdf(((1 - share) * res + share * pm) / sd)
    return run(d, s, K, carry, hfa, adj=cq * dq)[0]
ll = lambda p, m: metrics(p[m], S[m])["logloss"]
LO = np.array([5, 0, 0, 0, 3, 0]); HI = np.array([200, 1, 1, 1, 40, 3000]); ST = np.array([10, .08, .1, .1, 2, 200])
def tune(m, x0):
    f = lambda z: ll(preds(np.clip(z * ST, LO, HI)), m)
    r = minimize(f, x0 / ST, method="Nelder-Mead", options=dict(initial_simplex=np.vstack([x0 / ST] + list(x0 / ST + np.eye(6))), maxiter=220, xatol=.02, fatol=1e-6))
    return np.clip(r.x * ST, LO, HI)
t0 = time.time(); base = preds(np.array(PR["engine"])); print("one pass", round(time.time() - t0, 2), "s; matches v2:", np.abs(base - b["E"]).max())
out = {}
for mode in ("all seasons before", "last 8 seasons"):
    P = base.copy(); x = np.array(PR["engine"]); rows = []
    for Y in range(TUNE_LAST + 1, int(yr[pl].max()) + 1):
        first = TUNE_FIRST if mode == "all seasons before" else Y - 8
        m = pl & (yr >= first) & (yr < Y); x = tune(m, x); p = preds(x); P[yr == Y] = p[yr == Y]
        rows.append((Y, *np.round(x, 3))); print(mode, Y, np.round(x, 3), flush=True)
    out[mode] = (P, rows)
te = pl & (yr > TUNE_LAST); dec = te & (S != .5); rng = np.random.default_rng(0)
L = lambda p: -(S * np.log(p) + (1 - S) * np.log(1 - p))
print("\nseason  v2   " + "   ".join(out))
for Y in sorted(set(yr[te])):
    m = te & (yr == Y); print(Y, round(ll(base, m), 4), *[round(ll(P, m), 4) for P, _ in out.values()])
print("ALL", round(ll(base, te), 4), *[round(ll(P, te), 4) for P, _ in out.values()])
res_ = {}
for k, (P, rows) in out.items():
    z = (L(base) - L(P))[te]; bs = z[rng.integers(0, len(z), (4000, len(z)))].mean(1)
    better = sum(ll(P, te & (yr == Y)) < ll(base, te & (yr == Y)) for Y in sorted(set(yr[te])))
    acc = ((P[dec] > .5) == (S[dec] > .5)).mean(); acc0 = ((base[dec] > .5) == (S[dec] > .5)).mean()
    res_[k] = dict(gain=float(z.mean()), ci=np.percentile(bs, [2.5, 97.5]).round(5).tolist(), better=int(better), acc=float(acc), acc_v2=float(acc0), right_diff=int(round((acc - acc0) * dec.sum())), adopt=bool(z.mean() > 0 and better >= 5), params=rows)
    print(k, {a: b_ for a, b_ in res_[k].items() if a != "params"})
json.dump(res_, open("walkforward.json", "w"), indent=1, default=float)

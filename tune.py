"""Tune on 2010-2018, then score once on 2019 onward."""
import json, numpy as np, pandas as pd
from scipy.optimize import minimize
from engine import *
d = load(); d = d[d.result.notna()].reset_index(drop=True)
S = d.S.values; tune = d.season.between(TUNE_FIRST, TUNE_LAST).values; test = (d.season > TUNE_LAST).values
def opt(f, x0, scale, lo, hi):
    x0, scale, lo, hi = map(np.array, (x0, scale, lo, hi))
    def g(z):
        x = z * scale
        pen = np.sum(np.clip(lo - x, 0, None) / scale + np.clip(x - hi, 0, None) / scale)
        return f(np.clip(x, lo, hi)) + pen * .01
    simplex = np.vstack([x0 / scale] + [x0 / scale + np.eye(len(x0))[i] for i in range(len(x0))])
    r = minimize(g, x0 / scale, method="Nelder-Mead", options=dict(initial_simplex=simplex, xatol=.02, fatol=2e-7, maxiter=140))
    return np.clip(r.x * scale, lo, hi), r.fun
ll = lambda p, m: metrics(p[m], S[m])["logloss"]
hfa = rolling_hfa(d); print("home edge", {y: round(v) for y, v in zip(d.season, hfa)})
P, prm = {}, {}
for name, mm, k0 in (("plain Elo", False, 25.), ("margin Elo", True, 15.)):
    x, v = opt(lambda x: ll(run(d, S, *x, hfa, margin_mult=mm)[0], tune), [k0, .6], [8, .1], [1, 0], [120, 1])
    P[name] = run(d, S, *x, hfa, margin_mult=mm)[0]; prm[name] = x.tolist(); print(name, x.round(3), round(v, 5), flush=True)
best = None
for tag in ("all", "ng"):
    for t in (0, .25, .5, .75, 1):
        q, c = fit_pgwe(d, tag, t)
        x, v = opt(lambda x: ll(run(d, x[2] * S + (1 - x[2]) * q, *x[:2], hfa)[0], tune), [50., .6, .3], [10, .1, .2], [1, 0, 0], [150, 1, 1])
        print("GWBL", tag, t, x.round(3), round(v, 5), flush=True)
        if best is None or v < best[0]: best = (v, tag, t, x, q, c)
v, tag, t, x, q, c = best
P["GWBL"] = run(d, x[2] * S + (1 - x[2]) * q, *x[:2], hfa)[0]
prm["GWBL"] = dict(tag=tag, turnover_weight=t, K=x[0], carry=x[1], w=x[2], pgwe=c)
b, _ = opt(lambda z: ll(1 / (1 + np.exp(-z[0] * d.spread_line.values)), tune), [.14], [.03], [0], [1])
P["closing spread"] = 1 / (1 + np.exp(-b[0] * d.spread_line.values))
P["always home rate"] = np.full(len(d), S[tune].mean())
json.dump(prm, open("params.json", "w"), indent=1, default=float)
print(json.dumps(prm, default=float))
for lab, m in (("TUNE 2010-18", tune), ("TEST 2019-26", test)):
    print(lab, m.sum()); print(pd.DataFrame({k: metrics(p[m], S[m]) for k, p in P.items()}).T.round(4))
pd.DataFrame(P).assign(game_id=d.game_id, season=d.season, S=S).to_csv("data/preds.csv", index=False)
rng = np.random.default_rng(0); L = {k: -(S * np.log(p) + (1 - S) * np.log(1 - p)) for k, p in P.items()}
for o in ("plain Elo", "margin Elo", "closing spread"):
    z = (L[o] - L["GWBL"])[test]; bs = z[rng.integers(0, len(z), (5000, len(z)))].mean(1)
    print("logloss edge of GWBL over", o, z.mean().round(5), np.percentile(bs, [2.5, 97.5]).round(5), "P>0", (bs > 0).mean())
print(pd.DataFrame({k: pd.Series(l[test]).groupby(d.season[test].values).mean() for k, l in L.items()}).round(4))
#print("test accuracy when PGWE disagrees w/ result share:", ((q > .5) != (S > .5))[S != .5].mean())

g = prm["GWBL"]; s = g["w"] * S + (1 - g["w"]) * q; e = P["GWBL"]
flip = np.where(S == 1, s < e, np.where(S == 0, s > e, False))
print("share of test games that are bad win + good loss:", flip[test].mean())
# do the labels predict anything? winner's next-game residual vs plain Elo
rows = []
for i in np.where(test)[0]:
    if S[i] == .5: continue
    for tm, won in ((d.home_team[i], S[i] == 1), (d.away_team[i], S[i] == 0)):
        n = d.index[(d.index > i) & (d.season == d.season[i]) & ((d.home_team == tm) | (d.away_team == tm))]
        if len(n):
            j = n[0]; r = S[j] - P["plain Elo"][j]; r = r if d.home_team[j] == tm else -r
            rows.append((("Bad win" if flip[i] else "Good win") if won else ("Good loss" if flip[i] else "Bad loss"), r))
x = pd.DataFrame(rows, columns=["label", "r"])
print("next game vs plain Elo expectation"); print(x.groupby("label").r.agg(["mean", "sem", "size"]).round(4))

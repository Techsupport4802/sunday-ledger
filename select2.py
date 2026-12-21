"""Version two: retune the engine, then add variables one at a time. Uses 2010-18 only."""
import json, itertools
from scipy.optimize import minimize
from scipy.stats import norm
from features2 import *
d = load2(); F = situational(d); hfa = rolling_hfa(d); S = d.S.values; old = json.load(open("params.json"))["GWBL"]
tm = (d.season.between(TUNE_FIRST, TUNE_LAST) & d.S.notna()).values; yr = d.season.values
units, info = {}, {}
for s in STATS: units[s], info[s] = tuned_units(d, s); print(s, np.round(info[s], 4), flush=True)
pd_def = np.column_stack([units["pass"][:, 1], units["pass"][:, 3]])
best = min(((np.nanmean(qb_ratings(d, n, p, dc, .2, pd_def)[2][tm]), n, p, dc) for n in (100, 200, 350) for p in (-.12, -.08, -.04, 0) for dc in (.95, .97, .985)))
print("QB", best, flush=True)
q, _ = fit_pgwe(d, old["tag"], old["turnover_weight"]); res = d.result.values.astype(float)
def nm(f, x0, st, lo, hi, it=160):
    x0, st, lo, hi = map(np.array, (x0, st, lo, hi)); g = lambda z: f(np.clip(z * st, lo, hi)) + .01 * np.sum(np.clip(lo/st - z, 0, None) + np.clip(z - hi/st, 0, None))
    r = minimize(g, x0/st, method="Nelder-Mead", options=dict(initial_simplex=np.vstack([x0/st] + list(x0/st + np.eye(len(x0)))), maxiter=it, xatol=.02, fatol=1e-6))
    return np.clip(r.x * st, lo, hi), r.fun
ll = lambda p, m=tm: metrics(p[m], S[m])["logloss"]
# expected margin from down-to-down play, turnovers left out
X = d[["sr_all", "epa_nt_all", "n_all"]].values; mt = (d.season <= TUNE_LAST).values & d.S.notna().values
D3 = np.column_stack([d.sr_all, d.epa_nt_all, d.to_all]); bp = np.linalg.lstsq(D3[mt], res[mt], rcond=None)[0]; pm = D3[:, :2] @ bp[:2]
print("expected margin coefs", bp.round(2))
def score(w, share, sd): return w * S + (1 - w) * norm.cdf(((1 - share) * res + share * pm) / sd)
B = [1, 0, 0, 0, 4]; T = [300, 1, 1, 1, 40]; st = [10, .1, .1, .15, 3]
f1 = lambda x: ll(run(d, score(*x[2:5]), x[0], x[1], hfa)[0])
for nm_, lo, hi in (("margin only", [1,0,0,0,4], [300,1,0,0,40]), ("play only", [1,0,0,1,4], [300,1,0,1,40]), ("win+margin+play", B, T)):
    x0 = np.clip([75., .65, .1, .4, 12.], lo, hi); xx, vv = nm(f1, x0, st, lo, hi, 250); print(nm_, xx.round(3), round(vv, 5), flush=True)
x1 = xx
# quarterback change feeds the expected score, so a backup's games don't drag the team rating as much
bq = None
for mem in (.03, .06, .1, .15):
    chg = qb_ratings(d, *best[1:], mem, pd_def)[1]; dq = chg[:, 0] - chg[:, 1]
    f2 = lambda x: ll(run(d, score(*x[2:5]), x[0], x[1], hfa, adj=x[5] * dq)[0])
    x, v = nm(f2, [*x1, 400], st + [200], B + [0], T + [3000], 260); print("+QB memory", mem, x.round(3), round(v, 5), flush=True)
    if bq is None or v < bq[1]: bq = (x, v, mem)
x, v, mem = bq
lvl, chg, _ = qb_ratings(d, *best[1:], mem, pd_def); dq = chg[:, 0] - chg[:, 1]
E, pre, _, _ = run(d, score(*x[2:5]), x[0], x[1], hfa, adj=x[5] * dq); base = np.log(E / (1 - E)); dev = (pre - 1500) / 100
cand = {}
for s_ in STATS:
    u = units[s_]; cand["off/def " + s_] = np.column_stack([u[:, 0] - u[:, 2], u[:, 1] - u[:, 3]])
cand["off/def all"] = np.column_stack([cand["off/def pass"], cand["off/def rush"]])
cand["QB level"] = lvl[:, [0]] - lvl[:, [1]]
for c in ("rest", "bye", "travel", "division", "body_clock", "altitude"): cand[c] = F[[c]].values
cand["new coach"] = (F.nc_h.values * dev[:, 0] - F.nc_a.values * dev[:, 1])[:, None]
cand["wind"] = (F.wind.values / 10 * base)[:, None]
cand["OL injuries"] = F[["inj_ol"]].values
for k_, c in (("WR/TE/RB injuries", "skill"), ("DB injuries", "db"), ("front-seven injuries", "front")): cand[k_] = F[["inj_" + c]].values
years = range(TUNE_FIRST, TUNE_LAST + 1); dec = tm & (S != .5)
def fit(M, m): return LogisticRegression(C=1.0, fit_intercept=False, max_iter=500).fit(M[m], (S[m] > .5).astype(int)).coef_[0]
def design(names):
    M = np.column_stack([base] + [cand[n] for n in names]) if names else base[:, None]
    return M / M[dec].std(0)
def cv(names):
    M = design(names); out = []
    for y in years:
        c = fit(M, dec & (yr != y)); m = tm & (yr == y); out.append(ll(1 / (1 + np.exp(-M @ c)), m))
    return np.array(out)
W = np.array([(tm & (yr == y)).sum() for y in years]); avg = lambda a: (a * W).sum() / W.sum()
kept, cur = [], cv([]); print("base cv", round(avg(cur), 5))
first = True
while True:                       # rule set in advance: gain >= 0.0003 and better in at least 6 of 9 seasons
    t = sorted(((avg(cur) - avg(c), int((c < cur).sum()), n, c) for n in cand if n not in kept for c in [cv(kept + [n])]), key=lambda z: -z[0])
    if first:
        for g_, b_, n_, _ in t: print(f"  {n_:22s} gain {g_:+.5f}  better in {b_}/9")
        first = False; solo = [(n_, g_, b_) for g_, b_, n_, _ in t]
    ok = [z for z in t if z[0] >= .0003 and z[1] >= 6]
    if not ok: break
    kept.append(ok[0][2]); cur = ok[0][3]; print("KEEP", kept[-1], round(avg(cur), 5), flush=True)
raw = np.column_stack([base] + [cand[n] for n in kept]); sd = raw[dec].std(0); coef = fit(raw / sd, dec) / sd
print("coefs", coef.round(4))
json.dump(dict(engine=x.tolist(), memory=mem, qb=best[1:], units={k: v[1:] for k, v in info.items()}, kept=kept, coef=coef.tolist(), play=bp[:2].tolist(), solo=solo), open("params2.json", "w"), indent=1, default=float)

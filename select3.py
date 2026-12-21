from v3core import *
from scipy.optimize import minimize
d = load2(); S = d.S.values; yr = d.season.values; tm = (d.season.between(TUNE_FIRST, TUNE_LAST) & d.S.notna()).values; Y = range(TUNE_FIRST, TUNE_LAST + 1)
oldqb = (200, -.04, 0., .97, .03)
I0, e0, _ = inputs(d, oldqb); print("QB error, flat start", np.nanmean(e0[tm]).round(5))
u = unit_ratings(d, "pass", *V2["units"]["pass"])[0]; pdf = np.column_stack([u[:, 1], u[:, 3]])
best = min((np.nanmean(qb_v3(d, n, a, b, .97, .03, pdf)[1][tm]), n, a, b) for n in (100, 200, 300, 450) for a in (-.16, -.12, -.08, -.04) for b in (0, .05, .1, .15, .2))
print("QB error, draft-slot start", np.round(best, 4)); newqb = (*best[1:], .97, .03); I1, _, _ = inputs(d, newqb)
def ll(p, m): p = np.clip(p[m], 1e-6, 1 - 1e-6); return -(S[m] * np.log(p) + (1 - S[m]) * np.log(1 - p)).mean()
# a spec is a list of parameter names; anything left out keeps its neutral value
START = dict(K=55., carry=.85, sh=.05, sd=9.9, qb=800., Kgw=1., Kbw=1., Kgl=1., Kbl=1., shf=.3); STEP = dict(K=12., carry=.08, sh=.1, sd=1.5, qb=200., Kgw=.25, Kbw=.4, Kgl=.4, Kbl=.25, shf=.3)
def unpack(x, names):
    v = {**dict(Kgw=1., Kbw=1., Kgl=1., Kbl=1., shf=None), **dict(zip(names, x))}; s = np.clip(v["sh"], 0, 1)
    return dict(K=v["K"] * np.maximum([v["Kgw"], v["Kbw"], v["Kgl"], v["Kbl"]], 0), carry=float(np.clip(v["carry"], 0, 1)), sh=np.array([s, s if v["shf"] is None else np.clip(v["shf"], 0, 1)]), sd=float(max(v["sd"], 3)),
        cz=np.array([v.get(z, 0.) for z in ZN]), cg=np.array([v["qb"], v.get("inj_snaps", 0.), v.get("inj_star", 0.), v.get("luck_now", 0.)]))
def fit(I, names, m, x0=None):
    st = np.array([STEP.get(n, 12.) for n in names]); x0 = np.array([START.get(n, 0.) for n in names]) if x0 is None else x0
    f = lambda z: ll(engine(**I, **unpack(z * st, names))[0], m) + 2e-5 * sum((zz ** 2 if n not in START else 0) for zz, n in zip(z, names)) + 2e-5 * sum(((z_ * s_ - 1) / .5) ** 2 for z_, s_, n in zip(z, st, names) if n in ("Kgw", "Kbw", "Kgl", "Kbl"))
    z = x0 / st
    for _ in range(2): z = minimize(f, z, method="Nelder-Mead", options=dict(initial_simplex=np.vstack([z] + list(z + np.eye(len(z)))), maxiter=250 * len(z), xatol=.01, fatol=1e-7)).x
    return z * st
def cv(I, names):
    full = fit(I, names, tm); return np.array([ll(engine(**I, **unpack(fit(I, names, tm & (yr != y), full), names))[0], tm & (yr == y)) for y in Y]), full
W = np.array([(tm & (yr == y)).sum() for y in Y]); avg = lambda a: (a * W).sum() / W.sum()
B = ["K", "carry", "sh", "sd", "qb"]; ref, x = cv(I0, B); print("v2 rebuilt", avg(ref).round(5), dict(zip(B, x.round(3))), flush=True)
def show(n, c, x, names, r): print(f"{n:34s} cv {avg(c):.5f} gain {avg(r)-avg(c):+.5f} better {int((c<r).sum())}/9 ", {k: round(float(v), 2) for k, v in zip(names, x)}, flush=True)
results = []
def tryit(n, I, names, r):
    c, x = cv(I, names); show(n, c, x, names, r); results.append((n, float(avg(r) - avg(c)), int((c < r).sum()))); return c, x
tryit("draft-slot QB start", I1, B, ref)
tryit("four speeds", I0, ["K", "carry", "sh", "sd", "qb", "Kbw", "Kgl", "Kbl"], ref)
tryit("flipped-game scoreboard trust", I0, B + ["shf"], ref)
tryit("four speeds + trust", I0, B + ["Kbw", "Kgl", "Kbl", "shf"], ref)
for z in ZN + GN[1:]: tryit(z, I0, B + [z], ref)
# Vegas preseason win totals, as a yardstick only
w = pd.read_csv("data/win_totals.csv"); w["team"] = w.team.replace({"OAK": "LV", "SD": "LAC", "STL": "LA", "LAR": "LA"}); w["z"] = w.groupby("season").line.transform(lambda v: (v - v.mean()) / v.std()); wz = w.set_index(["season", "team"]).z.to_dict()
I2 = dict(I0); I2["zh"] = I0["zh"].copy(); I2["za"] = I0["za"].copy()
I2["zh"][:, 0] = [wz.get((y, t), 0) for y, t in zip(yr, d.home_team)]; I2["za"][:, 0] = [wz.get((y, t), 0) for y, t in zip(yr, d.away_team)]
tryit("YARDSTICK Vegas win totals", I2, B + ["pay"], ref)

cp = cv(I0, B + ["pay"])[0]; print("pay gain by season", dict(zip(Y, (ref - cp).round(4))))
# forward selection. Bar raised after last time: gain >= 0.0005 and better in at least 6 of 9 seasons
names, I, cur = list(B), I0, ref; kept = []
opts = {"draft-slot QB start": None, "four speeds": ["Kbw", "Kgl", "Kbl"], **{z: [z] for z in ZN + GN[1:]}}
while True:
    best = None
    for n, add in opts.items():
        if n in kept: continue
        II, nn = (I1, names) if add is None else (I, names + add); c, x = cv(II, nn); g, b = avg(cur) - avg(c), int((c < cur).sum())
        if g >= .0005 and b >= 6 and (best is None or g > best[0]): best = (g, b, n, II, nn, c, x)
    if best is None: break
    g, b, n, I, names, cur, x = best; kept.append(n); print("KEEP", n, f"gain {g:+.5f} {b}/9 cv {avg(cur):.5f}", flush=True)
final = fit(I, names, tm); print({k: round(float(v), 3) for k, v in zip(names, final)}, "tune", ll(engine(**I, **unpack(final, names))[0], tm).round(5))
u_ = unpack(final, names)
json.dump(dict(results=results, kept=kept, names=names, values=final.tolist(), engine={k: np.asarray(v).tolist() for k, v in u_.items()}, qb=list(newqb if "draft-slot QB start" in kept else oldqb)), open("params3.json", "w"), indent=1, default=float)

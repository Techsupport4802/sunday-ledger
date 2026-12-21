"""Version two, locked. Reads params2.json (fitted on 2010-18 by select2.py)."""
import json
from scipy.stats import norm
from features2 import *
PR = json.load(open(os.path.join(HERE, "params2.json"))); V1 = json.load(open(os.path.join(HERE, "params.json")))["GWBL"]
USE_EXTRAS = False   # byes, travel, DB injuries and early-down offense passed tuning but failed the 2019+ test
def build(d):
    hfa = rolling_hfa(d); F = situational(d)
    need = sorted({"pass"} | {n[8:] for n in PR["kept"] if n.startswith("off/def ")})
    u = {s: unit_ratings(d, s, *PR["units"][s])[0] for s in need}
    lvl, chg, _ = qb_ratings(d, *PR["qb"], PR["memory"], np.column_stack([u["pass"][:, 1], u["pass"][:, 3]]))
    K, carry, w, share, sd, cq = PR["engine"]
    pm = d[["sr_all", "epa_nt_all"]].values @ np.array(PR["play"])
    s = w * d.S.values + (1 - w) * norm.cdf(((1 - share) * d.result.values.astype(float) + share * pm) / sd)
    dq = chg[:, 0] - chg[:, 1]
    E, pre, post, R = run(d, s, K, carry, hfa, adj=cq * dq)
    cols = [np.log(E / (1 - E))]
    for n in PR["kept"]:
        if n.startswith("off/def "): x = u[n[8:]]; cols += [x[:, 0] - x[:, 2], x[:, 1] - x[:, 3]]
        elif n == "DB injuries": cols.append(F.inj_db.values)
        elif n == "QB level": cols.append(lvl[:, 0] - lvl[:, 1])
        else: cols.append(F[n].values)
    M = np.column_stack(cols)
    return dict(p=1 / (1 + np.exp(-M @ np.array(PR["coef"]))), E=E, R=R, lvl=lvl, chg=chg, M=M, hfa=hfa, pre=pre, post=post)
if __name__ == "__main__":
    d = load2(); b = build(d); S = d.S.values; pl = d.S.notna().values
    te = pl & (d.season > TUNE_LAST).values; tu = pl & d.season.between(TUNE_FIRST, TUNE_LAST).values
    old = pd.read_csv("data/preds.csv").set_index("game_id").reindex(d.game_id)
    P = {"v2": b["p"], "v2 engine+QB only": b["E"], "v1": old["GWBL"].values, "plain Elo": old["plain Elo"].values, "margin Elo": old["margin Elo"].values, "closing spread": old["closing spread"].values}
    for l, m in (("TUNE", tu), ("TEST", te)): print(l, m.sum()); print(pd.DataFrame({k: metrics(p[m], S[m]) for k, p in P.items()}).T.round(4))
    L = {k: -(S * np.log(p) + (1 - S) * np.log(1 - p)) for k, p in P.items()}; rng = np.random.default_rng(0)
    for o in P:
        if o == "v2 engine+QB only": continue
        z = (L[o] - L["v2 engine+QB only"])[te]; bs = z[rng.integers(0, len(z), (5000, len(z)))].mean(1); print("edge over", o, z.mean().round(5), np.percentile(bs, [2.5, 97.5]).round(5))
    print(pd.DataFrame({k: pd.Series(l[te]).groupby(d.season[te].values).mean() for k, l in L.items()}).round(4))
    bins = pd.cut(b["E"][te], [0, .2, .3, .4, .5, .6, .7, .8, 1]); print(pd.DataFrame(dict(p=b["E"][te], S=S[te])).groupby(bins, observed=True).agg(["mean", "size"]).round(3))
    # leak check: wreck every stat after a cutoff
    i = d.index[(d.season == 2023) & (d.week == 9)][0]; d2 = d.copy(); r = np.random.default_rng(1); m = (d2.index >= i) & pl
    d2.loc[m, "result"] = r.integers(-30, 30, m.sum()) + .5; d2.loc[m, ["sr_all", "epa_nt_all"]] = r.normal(size=(m.sum(), 2)); d2.loc[m, "S"] = (d2.loc[m, "result"] > 0) * 1.0   # earlier ties stay ties
    late = set(d.game_id[i:]); rd = pd.read_csv
    def fake(p, *a, **k):
        x = rd(p, *a, **k)
        if str(p).endswith(("units.csv", "qbs.csv")):
            z = x.game_id.isin(late)
            for c in x.columns[2:]:
                if c not in ("id", "size"): x[c] = x[c].astype(float); x.loc[z, c] = r.normal(size=z.sum())
        return x
    pd.read_csv = fake; b2 = build(d2); pd.read_csv = rd
    n0 = d.season.values <= 2023; print("leak: before", [np.abs(b2[k] - b[k])[:i + 1].max() for k in ("p", "E")], "after", np.abs(b2["E"] - b["E"])[i + 1:].max())
    pd.DataFrame(P).assign(game_id=d.game_id, season=d.season, S=S).to_csv("data/preds2.csv", index=False)
    u = d[(d.season == 2026) & (d.week == 15)].index; x = d.loc[u, ["away_team", "home_team", "away_qb_name", "home_qb_name", "spread_line"]].copy()
    x["v1"] = b["E"][u]; x["p"] = b["p"][u]; x["qa"], x["qh"] = b["lvl"][u, 1], b["lvl"][u, 0]; x["ca"], x["ch"] = b["chg"][u, 1], b["chg"][u, 0]; x["mk"] = old["closing spread"].values[u]
    print(x.round(3).to_string()); print(pd.Series(b["R"]).sort_values(ascending=False).round(0).to_dict())

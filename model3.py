"""Version three, locked. Reads params3.json (fitted on 2010-18 by select3.py)."""
from v3core import *
P3 = json.load(open(os.path.join(HERE, "params3.json")))
def build3(d):
    I, _, x = inputs(d, tuple(P3["qb"])); e = {k: (np.array(v, float) if isinstance(v, list) else v) for k, v in P3["engine"].items()}
    E, pre, R, kind = engine(**I, **e); return dict(p=E, pre=pre, R=dict(zip(x["teams"], R)), kind=kind, I=I, **{k: x[k] for k in ("chg", "q", "perf")})
if __name__ == "__main__":
    import io, contextlib
    d = load2(); b = build3(d); S = d.S.values; te = (d.S.notna() & (d.season > TUNE_LAST)).values
    old = pd.read_csv("data/preds2.csv").set_index("game_id").reindex(d.game_id)
    P = {"v3": b["p"], "v2": old["v2 engine+QB only"].values, "margin Elo": old["margin Elo"].values, "v1": old["v1"].values, "plain Elo": old["plain Elo"].values, "closing spread": old["closing spread"].values}
    print(pd.DataFrame({k: metrics(p[te], S[te]) for k, p in P.items()}).T.round(4))
    L = {k: -(S * np.log(p) + (1 - S) * np.log(1 - p)) for k, p in P.items()}; rng = np.random.default_rng(0)
    for o in list(P)[1:]:
        z = (L[o] - L["v3"])[te]; bs = z[rng.integers(0, len(z), (5000, len(z)))].mean(1); print("v3 edge over", o, z.mean().round(5), np.percentile(bs, [2.5, 97.5]).round(5))
    print(pd.DataFrame({k: pd.Series(l[te]).groupby(d.season[te].values).mean() for k, l in L.items()}).round(4))
    early = te & (d.week <= 6).values; late = te & ~early; print("weeks 1-6 / later, v2 vs v3:", [round(L[k][m].mean(), 4) for m in (early, late) for k in ("v2", "v3", "closing spread")])
    i = d.index[(d.season == 2023) & (d.week == 9)][0]; d2 = d.copy(); r = np.random.default_rng(1); m = (d2.index >= i) & d.S.notna()
    d2.loc[m, "result"] = r.integers(-30, 30, m.sum()) + .5; d2.loc[m, ["sr_all", "epa_nt_all"]] = r.normal(size=(m.sum(), 2)); d2.loc[m, "S"] = (d2.loc[m, "result"] > 0) * 1.0
    late_ = set(d.game_id[i:]); rd = pd.read_csv
    def fake(p, *a, **k):
        x = rd(p, *a, **k)
        if str(p).endswith(("units.csv", "qbs.csv")):
            z = x.game_id.isin(late_)
            for c in x.columns[2:]:
                if c not in ("id", "size"): x[c] = x[c].astype(float); x.loc[z, c] = r.normal(size=z.sum())
        return x
    pd.read_csv = fake; b2 = build3(d2); pd.read_csv = rd; print("leak check before/after:", np.abs(b2["p"] - b["p"])[:i + 1].max(), np.abs(b2["p"] - b["p"])[i + 1:].max())
    pd.DataFrame(P).assign(game_id=d.game_id, season=d.season, S=S).to_csv("data/preds3.csv", index=False)

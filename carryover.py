"""Do bad wins and good losses say anything about a team's next season?"""
from model2 import *
def table():
    d = load2(); b = build(d); q, _ = fit_pgwe(d, V1["tag"], V1["turnover_weight"]); s = V1["w"] * d.S + (1 - V1["w"]) * q; E = b["E"]
    x = []
    for t, S_, q_, s_, e_, m in ((d.home_team, d.S, q, s, E, d.result), (d.away_team, 1 - d.S, 1 - q, 1 - s, 1 - E, -d.result)):
        x.append(pd.DataFrame(dict(season=d.season, type=d.game_type, team=t, w=S_, q=q_, m=m, bw=((S_ == 1) & (s_ < e_)) * 1, gl=((S_ == 0) & (s_ > e_)) * 1, gw=((S_ == 1) & (s_ >= e_)) * 1, bl=((S_ == 0) & (s_ <= e_)) * 1)))
    x = pd.concat(x); x = x[x.w.notna() & (x.type == "REG")]
    g = x.groupby(["season", "team"]).agg(n=("w", "size"), w=("w", "mean"), q=("q", "mean"), m=("m", "mean"), bw=("bw", "sum"), gl=("gl", "sum"), gw=("gw", "sum"), bl=("bl", "sum")).reset_index()
    g["net"] = g.bw - g.gl; return g
def ols(y, *c):
    X = np.column_stack([np.ones(len(y)), *c]); b, *_ = np.linalg.lstsq(X, y, rcond=None); r = y - X @ b
    return b, b / np.sqrt(np.diag(np.linalg.inv(X.T @ X)) * (r @ r) / (len(y) - X.shape[1]))
if __name__ == "__main__":
    g = table(); n = g[["season", "team", "w"]].rename(columns=dict(w="nw")); n["season"] -= 1; j = g[g.season < 2025].merge(n, on=["season", "team"])
    for lab, a, c in (("2006-2017", 2006, 2017), ("2018-2024", 2018, 2024), ("all", 2006, 2024)):
        k = j[j.season.between(a, c)]; y = k.nw.values * 17
        print(lab, len(k)); 
        for nm, cs in (("record + net", (k.w * 17, k.net)), ("margin + net", (k.m, k.net)), ("record + margin + net", (k.w * 17, k.m, k.net)), ("margin + luck", (k.m, (k.w - k.q) * 17)), ("margin + play", (k.m, k.q * 17))):
            b_, t = ols(y, *cs); print(f"   {nm:24s} coef {b_[1:].round(2)} t {t[1:].round(2)}")
    j["bucket"] = pd.cut(j.net, [-9, -2, -1, 0, 1, 9], labels=["-2 or less", "-1", "0", "1", "2 or more"])
    print(j.groupby("bucket", observed=True).apply(lambda k: pd.Series(dict(teams=len(k), wins=17 * k.w.mean(), nextwins=17 * k.nw.mean(), change=17 * (k.nw - k.w).mean(), fell=(k.nw < k.w).mean())), include_groups=False).round(2))
    # same-record comparison: 10+ win pace teams
    z = j[j.w >= .6]; print("winning teams (.600+):"); print(z.groupby(z.net >= 2).apply(lambda k: pd.Series(dict(teams=len(k), wins=17 * k.w.mean(), nextwins=17 * k.nw.mean(), se=17 * k.nw.std() / len(k) ** .5)), include_groups=False).round(2))
    print(g[g.season == 2026].assign(luck=lambda x: (x.w - x.q) * x.n).sort_values("net", ascending=False)[["team", "n", "w", "gw", "bw", "gl", "bl", "net", "luck"]].round(2).to_string())

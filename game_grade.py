"""Game grade from -1 to 1.

grade = (won + margin score + play score) / 3 - what an average team would be expected to score in that game

won is 1 or 0. Margin score turns the final margin into 0 to 1. Play score is how often those stats win.
Zero means you did what an average team would have done against that opponent, at that site.
Usage: python game_grade.py nfl|cfb   (run inside the folder that holds that league's model code)
"""
import sys, os, json, numpy as np, pandas as pd
from scipy.stats import norm
# Calibration: better teams beat weaker ones more often than the raw ratings say, so rating gaps are stretched.
# Fitted on older seasons (NFL 2007-18, college 2016-21) with every game left out of its own ratings, then checked on later ones.
# Games against FCS teams aren't stretched: their baseline was already close (0.90 expected, 0.92 actual).
STRETCH = {"nfl": 1.174, "cfb": 1.312}[sys.argv[1]]
lg = sys.argv[1]; HERE = os.getcwd(); sys.path.insert(0, HERE)
if lg == "cfb":
    import grade_cfb as G
    d, I, x, u, R = G.run(); elo = dict(zip(x["teams"], R)); d["q"] = d.pw; d["hh"] = u["hfa"]; sd, share, prior = u["sd"], u["share"], 200
    g = d[(d.season == 2026) & d.S.notna() & (d.start_date < "2026-12-06T12")].copy(); g["H"] = np.where(g.home_division == "fbs", g.home_team, "FCS"); g["A"] = np.where(g.away_division == "fbs", g.away_team, "FCS"); g["hn"], g["an"] = g.home_team, g.away_team; g["hp"], g["ap"], g["date"] = g.home_points, g.away_points, g.start_date.str[:10]
else:
    from rankings2 import *
    d["hh"] = b["hfa"]; d["play"] = d.result; sd, share, prior = PR["engine"][4], 0., 120
    g = d[(d.season == Y) & d.S.notna()].copy(); g["H"], g["A"] = g.home_team, g.away_team; g["hn"], g["an"] = g.home_team.map(NAMES), g.away_team.map(NAMES); g["hp"], g["ap"], g["date"] = g.home_score, g.away_score, g.gameday
def strengths(g):
    T = sorted(set(g.H) | set(g.A)); ix = {t: i for i, t in enumerate(T)}; X = np.zeros((len(g), len(T))); n = np.arange(len(g)); X[n, g.H.map(ix)] = 1; X[n, g.A.map(ix)] -= 1
    s = norm.cdf(((1 - share) * g.result + share * g.play) / sd).astype(float); off = np.where(g.neutral, 0, g.hh); k = np.log(10) / 400; r = np.zeros(len(T)); pv = np.array([600. if t == "FCS" else prior for t in T])
    for _ in range(60): e = 1 / (1 + 10 ** (-(X @ r + off) / 400)); r += np.linalg.solve((X * (k * k * e * (1 - e))[:, None]).T @ X + np.diag(1 / pv ** 2), k * X.T @ (s - e) - r / pv ** 2)
    return dict(zip(T, r)), off
st, off = strengths(g); avg = np.mean([v for t, v in st.items() if t != "FCS"]); L = []
for r, o in zip(g.itertuples(), off):
    for t, opp, tn, on, sg, pf, pa in ((r.H, r.A, r.hn, r.an, 1, r.hp, r.ap), (r.A, r.H, r.an, r.hn, -1, r.ap, r.hp)):
        if t == "FCS": continue
        S = r.S if sg == 1 else 1 - r.S; q = r.q if sg == 1 else 1 - r.q; m = float(norm.cdf(sg * r.result / sd)); e = 1 / (1 + 10 ** (-(1. if opp == "FCS" else STRETCH) * (avg - st[opp] + sg * o) / 400))
        site = "vs " if sg == 1 or r.neutral else "at "; res = "W" if S == 1 else "L" if S == 0 else "T"
        L.append(dict(id=f"{tn}|{r.date}", team=tn, code=t, week=int(r.week), date=r.date, opp=site + on + (" (neutral)" if r.neutral else ""), score=f"{res} {int(pf)}-{int(pa)}", S=S, margin=100 * m, stats=100 * q, average=100 * e, grade=(S + m + q) / 3 - e, m=m, q=q, e=e))
L = pd.DataFrame(L).sort_values(["team", "date"]); assert L.grade.between(-1, 1).all() and not L.id.duplicated().any()
def table(L):
    T = L.groupby("team").agg(w=("S", lambda v: int((v == 1).sum())), l=("S", lambda v: int((v == 0).sum())), t=("S", lambda v: int((v == .5).sum())), grade=("grade", "mean"), code=("code", "first")); T["rank"] = T.grade.rank(ascending=False, method="first").astype(int)
    i, j = L.loc[L.groupby("team").grade.idxmax()].set_index("team"), L.loc[L.groupby("team").grade.idxmin()].set_index("team")
    f = lambda r: f"{r.grade:+.2f} {r.opp.replace(' (neutral)', '')}"; T["best"], T["worst"] = i.apply(f, axis=1), j.apply(f, axis=1); return T
if __name__ == "__main__":
    T = table(L); os.makedirs("out", exist_ok=True); me = open(os.path.abspath(__file__)).read()
    meta = [dict(label="game_grade.py", value=me, type="code", lang="python"), dict(label="Data", value="cfbfastR; committee ranking from collegefootballplayoff.com, December 6, 2026" if lg == "cfb" else "nflverse")]
    dump = lambda n, rows: json.dump(dict(rows=rows, meta=meta), open(f"out/{n}.json", "w"), allow_nan=False)
    rec = lambda r: f"{r.w}-{r.l}" + (f"-{r.t}" if r.t else "")
    if lg == "cfb":
        cf = {t: i + 1 for i, t in enumerate(G.CFP)}; po = pd.Series({t: elo[t] for t in T.index}).rank(ascending=False).astype(int); conf = {**dict(zip(g.hn, g.home_conference)), **dict(zip(g.an, g.away_conference))}
        rows = [dict(rank=r["rank"], team=t, conf=conf[t].replace("FBS Independents", "Independent"), record=rec(r), grade=round(r.grade, 2), best=r.best, worst=r.worst, committee=str(cf[t]) if t in cf else "NR", gap=cf[t] - r["rank"] if t in cf else None, power=int(po[t])) for t, r in T.sort_values("rank").iterrows()]
        c = pd.Series(cf); wt = []
        for w in range(0, 101, 10):
            a = (w / 100 * L.S + (1 - w / 100) * (L.m + L.q) / 2 - L.e).groupby(L.team).mean().rank(ascending=False); wt.append(dict(weight=w, match=round(float(c.corr(a[c.index], method="spearman")), 3), top11=len(set(a[a <= 11].index) & set(G.CFP[:11]))))
        dump("weights2", wt); print(wt); print("match", c.corr(T["rank"][c.index], method="spearman").round(3))
    else:
        wp = (T.w + .5 * T.t) / (T.w + T.l + T.t); T["wr"] = wp.rank(ascending=False, method="min").astype(int); nm = {v: k for k, v in NAMES.items()}
        rows = [dict(rank=r["rank"], team=t, record=rec(r), grade=round(r.grade, 2), best=r.best, worst=r.worst, record_rank=int(r.wr), qb=qbn[r.code][0], qb_points=round(qbn[r.code][1]), rating=round(rate[r.code]), power=int(pd.Series(rate).rank(ascending=False)[r.code])) for t, r in T.sort_values("rank").iterrows()]
    dump("grades", rows); dump("gamelog", [dict(id=r.id, team=r.team, week=r.week, opp=r.opp, score=r.score, margin=round(r.margin), stats=round(r.stats), average=round(r.average), grade=round(r.grade, 2)) for r in L.itertuples()])
    odd = pd.concat([L[L.S == 1].nsmallest(8, "grade"), L[L.S == 0].nlargest(8, "grade")]); dump("odd", [dict(id=r.id, kind="Win" if r.S == 1 else "Loss", week=r.week, team=r.team, opp=r.opp, score=r.score, stats=round(r.stats), average=round(r.average), grade=round(r.grade, 2)) for r in odd.itertuples()])
    pd.set_option("display.width", 200); print(pd.DataFrame(rows).head(16).to_string(index=False)); print(odd[["week", "team", "opp", "score", "stats", "average", "grade"]].round(2).to_string(index=False)); print("wins below 0:", int((L.grade[L.S == 1] < 0).sum()), "of", int((L.S == 1).sum()), "losses above 0:", int((L.grade[L.S == 0] > 0).sum()), "range", L.grade.min().round(2), L.grade.max().round(2)); print(L.nlargest(3, "grade")[["team", "opp", "score", "grade"]].round(2).to_string(), L.nsmallest(3, "grade")[["team", "opp", "score", "grade"]].round(2).to_string())
    if lg == "cfb": print(T.loc[["BYU", "Alabama", "Boise State", "New Mexico", "Ohio State", "USC"], ["rank", "grade"]].round(3))

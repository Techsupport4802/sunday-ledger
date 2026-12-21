"""This season's rankings, game labels and upcoming predictions."""
import json, sys
from engine import *
RESUME_W, BENCH_RANK = 0.70, 14        # result weight; benchmark = average of the top 14 teams
d = load(); prm = json.load(open(os.path.join(HERE, "params.json")))["GWBL"]
Y = int(d.season.max()); hfa = rolling_hfa(d)
q, _ = fit_pgwe(d, prm["tag"], prm["turnover_weight"])
d["q"] = q; d["score"] = prm["w"] * d.S + (1 - prm["w"]) * d.q
E, pre, post, R = run(d, d.score.values, prm["K"], prm["carry"], hfa)
d["E"], d["hfa"], d["pre_h"], d["pre_a"], d["post_h"] = E, hfa, pre[:, 0], pre[:, 1], post[:, 0]
cur = d[d.season == Y]; pl = cur[cur.S.notna()].copy(); up = cur[cur.S.isna()]
sr = solve_season(pl, pl.score.values, pl.hfa.values)
bench = np.mean(sorted(sr.values())[-BENCH_RANK:])
def label(win, good): return ("Good " if good else "Bad ") + ("win" if win else "loss")
logs = []
for _, g in pl.iterrows():
    hf = 0 if g.neutral else g.hfa
    for t, o, s, won, qq, home, gain, pf, pa in (
        (g.home_team, g.away_team, g.score, g.S, g.q, 1, g.post_h - g.pre_h, g.home_score, g.away_score),
        (g.away_team, g.home_team, 1 - g.score, 1 - g.S, 1 - g.q, 0, g.pre_h - g.post_h, g.away_score, g.home_score)):
        eb = expect(bench - sr[o] + (hf if home else -hf))
        logs.append(dict(team=t, opp=o, week=int(g.week), home=home, pf=int(pf), pa=int(pa), won=won, pgwe=qq,
             pre_e=g.E if home else 1 - g.E, elo_change=gain, elo_label="Tie" if won == .5 else label(won == 1, gain > 0),
             label="Tie" if won == .5 else label(won == 1, s > eb), bench_e=eb,
             resume=RESUME_W * won + (1 - RESUME_W) * qq - eb))
L = pd.DataFrame(logs)
T = L.groupby("team").agg(W=("won", lambda x: int((x == 1).sum())), Lo=("won", lambda x: int((x == 0).sum())), T=("won", lambda x: int((x == .5).sum())), resume=("resume", "sum"), n=("won", "size"))
for k in ("Good win", "Bad win", "Good loss", "Bad loss"): T[k] = L[L.label == k].groupby("team").size()
T = T.fillna(0); T["elo"] = pd.Series({t: R[t] for t in T.index}); T["season_rating"] = pd.Series(sr)
T["pred_rank"] = T.elo.rank(ascending=False).astype(int); T["res_rank"] = T.resume.rank(ascending=False).astype(int)
L.to_csv(os.path.join(HERE, "data", "game_log.csv"), index=False); T.to_csv(os.path.join(HERE, "data", "rankings.csv"))
nw = up.week.min(); U = up[up.week == nw][["week", "gameday", "away_team", "home_team", "neutral", "E", "spread_line"]]
U.to_csv(os.path.join(HERE, "data", "upcoming.csv"), index=False)
if __name__ == "__main__":
    pd.set_option("display.width", 200); pd.set_option("display.max_rows", 100)
    print("season", Y, "played", len(pl), "benchmark", round(bench)); print(T.sort_values("res_rank").round(2)); print(U.round(3))
    print("résumé labels", L.label.value_counts().to_dict()); print("Elo labels", L.elo_label.value_counts().to_dict())
    c = ["team", "opp", "week", "pf", "pa", "pgwe", "bench_e", "pre_e", "elo_change", "label", "elo_label"]
    print(L[L.won == 0].sort_values("elo_change").tail(6)[c].round(2)); print(L[L.won == 1].sort_values("elo_change").head(6)[c].round(2))
    print("sum of Elo changes", round(L.elo_change.sum(), 6))

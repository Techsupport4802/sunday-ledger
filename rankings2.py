"""Version two rankings, game labels, next week's picks and the running pick log."""
import datetime
from model2 import *
RESUME_W, BENCH_RANK = 0.70, 14
NAMES = dict(ARI="Cardinals",ATL="Falcons",BAL="Ravens",BUF="Bills",CAR="Panthers",CHI="Bears",CIN="Bengals",CLE="Browns",DAL="Cowboys",DEN="Broncos",DET="Lions",GB="Packers",HOU="Texans",IND="Colts",JAX="Jaguars",KC="Chiefs",LA="Rams",LAC="Chargers",LV="Raiders",MIA="Dolphins",MIN="Vikings",NE="Patriots",NO="Saints",NYG="Giants",NYJ="Jets",PHI="Eagles",PIT="Steelers",SEA="Seahawks",SF="49ers",TB="Buccaneers",TEN="Titans",WAS="Commanders")
d = load2(); b = build(d); Y = int(d[d.S.notna()].season.max()); cq = PR["engine"][5]
q, _ = fit_pgwe(d, V1["tag"], V1["turnover_weight"]); d["q"] = q
d["perf"] = V1["w"] * d.S + (1 - V1["w"]) * d.q              # how well each game was played
d["p"] = b["p"] if USE_EXTRAS else b["E"]; d["hfa"] = b["hfa"]
cur = d[d.season == Y]; pl = cur[cur.S.notna()]; up = cur[cur.S.isna()]; wk = int(up.week.min()) if len(up) else None; nx = up[up.week == wk] if len(up) else up
sr = solve_season(pl, pl.perf.values, pl.hfa.values); bench = np.mean(sorted(sr.values())[-BENCH_RANK:])
# a team's rating includes the quarterback listed for its next game
rate, qbn = dict(b["R"]), {}
for i in up.index[::-1]:
    for j, (t, n, id_) in enumerate(((d.home_team[i], d.home_qb_name[i], d.home_qb_id[i]), (d.away_team[i], d.away_qb_name[i], d.away_qb_id[i]))):
        if id_ == id_: rate[t] = b["R"][t] + cq * b["chg"][i, j]; qbn[t] = (n, cq * b["chg"][i, j])
logs = []
for g in pl.itertuples():
    hf = 0 if g.neutral else g.hfa
    for t, o, s, won, qq, home, e, pf, pa in ((g.home_team, g.away_team, g.perf, g.S, g.q, 1, g.p, g.home_score, g.away_score), (g.away_team, g.home_team, 1 - g.perf, 1 - g.S, 1 - g.q, 0, 1 - g.p, g.away_score, g.home_score)):
        eb = expect(bench - sr[o] + (hf if home else -hf))
        lab = "Tie" if won == .5 else ("Good " if s > e else "Bad ") + ("win" if won == 1 else "loss")
        logs.append(dict(team=t, opp=o, week=int(g.week), pf=int(pf), pa=int(pa), won=won, stats=qq, expected=e, perf=s, label=lab, resume=RESUME_W * won + (1 - RESUME_W) * qq - eb))
L = pd.DataFrame(logs); C = pd.crosstab(L.team, L.label).reindex(columns=["Good win", "Bad win", "Good loss", "Bad loss", "Tie"], fill_value=0)
T = pd.DataFrame(dict(rating=pd.Series(rate), resume=L.groupby("team").resume.sum())).join(C)
for c, v in (("W", 1), ("Lo", 0), ("T", .5)): T[c] = L[L.won == v].groupby("team").size()
T = T.fillna(0); T["pr"] = T.rating.rank(ascending=False).astype(int); T["rr"] = T.resume.rank(ascending=False).astype(int)
spr = d[d.season.between(TUNE_FIRST, TUNE_LAST) & (d.S != .5) & d.S.notna()]
bb = LogisticRegression(C=1e6, fit_intercept=False).fit(spr[["spread_line"]], spr.S.astype(int)).coef_[0][0]
picks = []
for g in nx.itertuples():
    hp = g.p >= .5; mk = 1 / (1 + np.exp(-bb * g.spread_line)); h, a, sp = NAMES[g.home_team], NAMES[g.away_team], g.spread_line
    m, k = [round(100 * (x if hp else 1 - x)) for x in (g.p, mk)]
    picks.append(dict(game=f"{a} at {h}", date=g.gameday, quarterbacks=f"{g.away_qb_name} / {g.home_qb_name}", pick=h if hp else a, model=m, market=k, gap=m - k, line="Pick" if sp == 0 else f"{h if sp > 0 else a} -{abs(sp):g}"))
# locked pick log: a game's prediction is written once and never overwritten
lp = os.path.join(HERE, "pick_log.csv"); new = nx[["game_id", "gameday", "away_team", "home_team", "away_qb_name", "home_qb_name", "p", "spread_line"]].rename(columns=dict(p="home_win_prob")).assign(logged_at=datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"))
log = pd.read_csv(lp) if os.path.exists(lp) else new.iloc[:0]
log = pd.concat([log, new[~new.game_id.isin(log.game_id)]]); log.to_csv(lp, index=False)
done = log.merge(d[d.S.notna()][["game_id", "S"]], on="game_id")
if __name__ == "__main__":
    if len(done): print("live record since Week 15, 2026:", len(done), metrics(done.home_win_prob.values, done.S.values))
    print(T.sort_values("pr").round(2).to_string()); print(pd.DataFrame(picks).to_string())
    print({t: (n, round(v)) for t, (n, v) in sorted(qbn.items(), key=lambda z: z[1][1])})
    print(L[L.label == "Bad win"].assign(gap=lambda x: x.perf - x.expected).sort_values("gap").round(2).to_string())

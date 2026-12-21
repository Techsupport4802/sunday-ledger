"""Writes the website's data files to site/data/. Run after the weekly refresh:
python build_features.py --refresh && python build_extras.py --refresh && python export_site.py
Add --all to rebuild every past season (only needed once, or after changing the model)."""
import json, os, sys
from rankings2 import *          # refreshes the model, current ratings and the pick log
from weekly import season_weeks, TEAM_DIV
STRETCH = 1.174; SD = PR["engine"][4]; OUT = os.path.join(HERE, "site", "data"); os.makedirs(OUT, exist_ok=True)
ALL = "--all" in sys.argv; K, carry, w_, share, sd_, cq_ = PR["engine"]
d["hh"] = b["hfa"]; d["dq"] = b["chg"][:, 0] - b["chg"][:, 1]
d["pm"] = d[["sr_all", "epa_nt_all"]].values @ np.array(PR["play"])
def clean(x):
    """Browsers can't read NaN in JSON, so a missing number becomes null. allow_nan=False makes any leftover fail the run instead of breaking the site."""
    if isinstance(x, dict): return {k: clean(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)): return [clean(v) for v in x]
    if isinstance(x, (float, np.floating)): return None if x != x else float(x)
    if isinstance(x, np.integer): return int(x)
    if isinstance(x, np.bool_): return bool(x)
    return x
def dump(name, obj):
    s = json.dumps(clean(obj), separators=(",", ":"), default=str, allow_nan=False)
    open(os.path.join(OUT, name + ".json"), "w").write(s)
def strengths(g):
    T = sorted(set(g.home_team) | set(g.away_team)); ix = {t: i for i, t in enumerate(T)}; X = np.zeros((len(g), len(T))); n = np.arange(len(g))
    X[n, g.home_team.map(ix)] = 1; X[n, g.away_team.map(ix)] -= 1
    s = norm.cdf(g.result.values.astype(float) / SD); off = np.where(g.neutral, 0, g.hh); k = np.log(10) / 400; r = np.zeros(len(T))
    for _ in range(60): e = 1 / (1 + 10 ** (-(X @ r + off) / 400)); r += np.linalg.solve((X * (k * k * e * (1 - e))[:, None]).T @ X + np.eye(len(T)) / 120 ** 2, k * X.T @ (s - e) - r / 120 ** 2)
    return dict(zip(T, r)), off
def grade_games(g):
    """One row per team per game: the -1 to 1 grade and its parts."""
    st, off = strengths(g); avg = np.mean(list(st.values())); L = []
    for r, o in zip(g.itertuples(), off):
        for t, opp, sg, pf, pa in ((r.home_team, r.away_team, 1, r.home_score, r.away_score), (r.away_team, r.home_team, -1, r.away_score, r.home_score)):
            S = r.S if sg == 1 else 1 - r.S; q = r.q if sg == 1 else 1 - r.q; m = float(norm.cdf(sg * r.result / SD))
            e = 1 / (1 + 10 ** (-STRETCH * (avg - st[opp] + sg * o) / 400))
            L.append(dict(team=t, opp=opp, week=int(r.week), post=r.game_type != "REG", home=sg == 1 and not r.neutral, neutral=bool(r.neutral), gid=r.game_id,
                          pf=int(pf), pa=int(pa), S=S, m=m, q=q, e=e, grade=(S + m + q) / 3 - e, epa=sg * r.epa_all, sr=sg * r.sr_all))
    return pd.DataFrame(L), st
grades_upto = lambda mask: grade_games(d[mask]).__getitem__(0).groupby("team").grade.mean().to_dict()
last = {}
for i in np.where(d.S.notna())[0]: last[(d.season[i], d.home_team[i])] = b["post"][i, 0]; last[(d.season[i], d.away_team[i])] = b["post"][i, 1]
lvl_last = {}
for i in np.where(d.S.notna())[0]: lvl_last[(d.season[i], d.home_team[i])] = (b["lvl"][i, 0], d.home_qb_name[i]); lvl_last[(d.season[i], d.away_team[i])] = (b["lvl"][i, 1], d.away_qb_name[i])
site = lambda r: ("vs " if r.home or r.neutral else "at ") + r.opp
rec = lambda r: ("W" if r.S == 1 else "L" if r.S == 0 else "T") + f" {r.pf}-{r.pa}"
def season_file(y):
    L, st = grade_games(d[(d.season == y) & d.S.notna()]); R = L[~L.post]
    Ws = R.groupby("team").S.apply(lambda v: (v == 1).sum()); Ls = R.groupby("team").S.apply(lambda v: (v == 0).sum()); Ts = R.groupby("team").S.apply(lambda v: (v == .5).sum())
    wp = (Ws + .5 * Ts) / (Ws + Ls + Ts); winning = set(wp[wp > .5].index); oneS = R[(R.pf - R.pa).abs() <= 8]
    pw = {t: (rate[t] if y == Y else last[(y, t)]) for t in st}; prk = pd.Series(pw).rank(ascending=False, method="first").astype(int)
    G = L.groupby("team").grade.mean(); grk = G.rank(ascending=False, method="first").astype(int)
    sos = R.assign(o=R.opp.map(st)).groupby("team").o.mean(); sosr = sos.rank(ascending=False, method="min").astype(int); epa = R.groupby("team").epa.mean()
    up = {}
    if y == Y:
        for i in np.where(((d.season == Y) & d.S.isna()).values)[0]:
            for j, (t, o) in enumerate(((d.home_team[i], d.away_team[i]), (d.away_team[i], d.home_team[i]))):
                p = b["E"][i] if j == 0 else 1 - b["E"][i]
                up.setdefault(t, []).append([int(d.week[i]), ("vs " if j == 0 or d.neutral[i] else "at ") + o, str(d.gameday[i]), round(float(p), 3)])
    teams = []
    for t in sorted(st):
        rt = R[R.team == t].sort_values("week"); lt = L[L.team == t].sort_values("week"); bi, wi = lt.grade.idxmax(), lt.grade.idxmin(); q = lvl_last[(y, t)]
        teams.append(dict(t=t, div=TEAM_DIV[t], w=int(Ws[t]), l=int(Ls[t]), ti=int(Ts[t]), pd=round(float((rt.pf - rt.pa).mean()), 1), pf=round(float(rt.pf.mean()), 1), pa=round(float(rt.pa.mean()), 1),
            last4=round(float((rt.pf - rt.pa).tail(4).mean()), 1), sos=round(float(sos[t]), 1), sosr=int(sosr[t]), epa=round(float(epa[t]), 3),
            qw=int(((rt.S == 1) & rt.opp.isin(winning)).sum()), qg=int(rt.opp.isin(winning).sum()),
            ow=int(((oneS.team == t) & (oneS.S == 1)).sum()), ol=int(((oneS.team == t) & (oneS.S == 0)).sum()),
            qb=(qbn[t][0] if y == Y and t in qbn else q[1]) if isinstance(q[1], str) else "", qbv=round(float(q[0]), 3),
            power=round(float(pw[t])), prank=int(prk[t]), grade=round(float(G[t]), 3), grank=int(grk[t]),
            best=f"{lt.loc[bi].grade:+.2f} {site(lt.loc[bi])} ({rec(lt.loc[bi])})", worst=f"{lt.loc[wi].grade:+.2f} {site(lt.loc[wi])} ({rec(lt.loc[wi])})",
            games=[[int(r.week), int(r.post), site(r), rec(r), round(float(r.grade), 2)] for r in lt.itertuples()], upcoming=up.get(t, [])))
    weeks = int(d[(d.season == y) & d.S.notna() & (d.game_type == "REG")].week.max())
    dump(f"season_{y}", dict(season=y, weeks=weeks, teams=teams)); return L

for y in range(2006, Y + 1):
    if y == Y or ALL or not os.path.exists(os.path.join(OUT, f"season_{y}.json")): L = season_file(y)
    if y == Y or ALL or not os.path.exists(os.path.join(OUT, f"weeks_{y}.json")):
        dump(f"weeks_{y}", dict(season=y, weeks=season_weeks(d, b, cq_, y, grades_upto, np.random.default_rng(y), detail=(y == Y)))); print("weeks", y, flush=True)
gpath = os.path.join(HERE, "out", "grades.json")
if os.path.exists(gpath):
    G = L.groupby("team").grade.mean(); gg = json.load(open(gpath))["rows"]; nm = {v: k for k, v in NAMES.items()}
    print("grade check vs game_grade.py (may lag a week):", max(abs(r["grade"] - round(G[nm[r["team"]]], 2)) for r in gg))
# games for the in-browser model
cols = ["season", "week", "game_type", "home_team", "away_team", "home_score", "away_score", "neutral", "hh", "pm", "dq", "spread_line"]
nn = lambda v, k=6: None if v != v else round(float(v), k)
rows = [[int(r.season), int(r.week), int(r.game_type != "REG"), r.home_team, r.away_team, None if r.home_score != r.home_score else int(r.home_score), None if r.away_score != r.away_score else int(r.away_score),
         int(r.neutral), nn(r.hh), nn(r.pm), nn(r.dq), nn(r.spread_line, 1)] for r in d[cols].itertuples()]
dump("games", dict(cols=cols, games=rows, defaults=dict(K=K, carry=carry, w=w_, share=share, sd=sd_, qb=cq_), test_from=TUNE_LAST + 1, E=[round(float(x), 7) for x in b["E"]]))
# worked example for the how-it-works page: the most recent game of the current No. 1 team
top = max(rate, key=rate.get); i = int(np.where(((d.home_team == top) | (d.away_team == top)) & d.S.notna())[0][-1]); g = d.loc[i]
Lg = grade_games(d[(d.season == Y) & d.S.notna()])[0]; row = Lg[(Lg.gid == g.game_id) & (Lg.team == top)].iloc[0]
pm = float(g.pm); res = float(g.result); s = float(w_ * g.S + (1 - w_) * norm.cdf(((1 - share) * res + share * pm) / sd_))
ex = dict(team=top, home=g.home_team, away=g.away_team, hs=int(g.home_score), as_=int(g.away_score), week=int(g.week), season=Y, neutral=bool(g.neutral),
          pre_h=round(float(b["pre"][i, 0]), 1), pre_a=round(float(b["pre"][i, 1]), 1), hfa=round(float(0 if g.neutral else g.hh), 1), qb=round(float(cq_ * g.dq), 1),
          E=round(float(b["E"][i]), 3), margin_part=round(float(norm.cdf(res / sd_)), 3), s=round(s, 3), K=round(K, 1), delta=round(float(K * (s - b["E"][i])), 1),
          post_h=round(float(b["post"][i, 0]), 1), post_a=round(float(b["post"][i, 1]), 1),
          g_S=row.S, g_m=round(row.m, 3), g_q=round(row.q, 3), g_e=round(row.e, 3), g_grade=round(row.grade, 3), opp=row.opp, side_home=bool(row.home))
params = dict(K=round(K, 1), carry=round(carry, 3), w=w_, share=round(share, 3), sd=round(sd_, 2), qb=round(cq_), hfa=round(float(b["hfa"][d.index[d.season == Y][0]]), 1), stretch=STRETCH)
# track record and the public pick log
pl = d.S.notna() & (d.S != .5); bt = []
for y in range(TUNE_LAST + 1, Y + 1):
    m = (pl & (d.season == y)).values; sp = m & (d.spread_line != 0).values
    bt.append(dict(season=y, games=int(m.sum()), model=round(float(((b["E"][m] > .5) == (d.S.values[m] > .5)).mean()), 3), vegas=round(float(((d.spread_line.values[sp] > 0) == (d.S.values[sp] > .5)).mean()), 3), home=round(float((d.S.values[m] > .5).mean()), 4)))
lg = log.merge(d[["game_id", "S", "home_score", "away_score", "week", "season"]], on="game_id", how="left")
live = [dict(id=r.game_id, season=int(r.season), week=int(r.week), date=r.gameday, away=r.away_team, home=r.home_team, aqb=r.away_qb_name, hqb=r.home_qb_name, p=round(float(r.home_win_prob), 3),
             line=None if r.spread_line != r.spread_line else float(r.spread_line), logged=r.logged_at,
             score=None if r.S != r.S else f"{int(r.away_score)}-{int(r.home_score)}", S=None if r.S != r.S else float(r.S)) for r in lg.itertuples()]
cw = d[(d.season == Y) & d.S.notna() & (d.game_type == "REG")].week
# kickoff times (UTC) for every game from 2026 on, so the reader's picks can be checked against kickoff
from zoneinfo import ZoneInfo
_s = pd.read_csv(os.path.join(HERE if "HERE" in globals() else os.path.dirname(os.path.abspath(__file__)), "data", "games.csv"), usecols=["game_id", "season", "gameday", "gametime"])
_s = _s[(_s.season >= 2026) & _s.gametime.notna()]
dump("kickoffs", {g: pd.Timestamp(f"{day} {tm}").tz_localize(ZoneInfo("America/New_York")).tz_convert("UTC").strftime("%Y-%m-%dT%H:%M:%SZ") for g, day, tm in zip(_s.game_id, _s.gameday, _s.gametime)})
dump("meta", dict(generated=pd.Timestamp.now(tz="UTC").strftime("%Y-%m-%dT%H:%M:%SZ"), backtest=bt, live=live, picks=picks, updated=str(d[d.S.notna()].gameday.max()), current=Y, week=int(cw.max()) if len(cw) else 0,
                  seasons=list(range(2006, Y + 1)), names=NAMES, example=ex, params=params))
print(pd.DataFrame(bt).to_string()); print(ex)
# breakdowns for every played game this season: the game's stats and each step of the model's math
def offense(y):
    """Each side's offense in each game, counted the same way as build_features.py: plays, success rate, EPA per play with turnover plays removed, turnovers."""
    p = pd.read_parquet(os.path.join(HERE, "data", f"pbp_{y}.parquet"), columns=["game_id", "posteam_type", "pass", "rush", "epa", "success", "interception", "fumble_lost"])
    p = p[((p["pass"] == 1) | (p["rush"] == 1)) & p.epa.notna() & p.posteam_type.notna()].copy()
    p["to"] = ((p.interception == 1) | (p.fumble_lost == 1)).astype(int); p["epa_nt"] = p.epa.where(p.to == 0)
    return p.groupby(["game_id", "posteam_type"]).agg(n=("epa", "size"), sr=("success", "mean"), epa=("epa_nt", "mean"), to=("to", "sum"))
OFF = offense(Y); BD = {}
for i in np.where(((d.season == Y) & d.S.notna()).values)[0]:
    g = d.loc[i]; res = float(g.result); pm_ = float(g.pm); blend = (1 - share) * res + share * pm_; s = float(w_ * g.S + (1 - w_) * norm.cdf(blend / sd_))
    side = lambda t: (lambda r: dict(S=r.S, m=round(r.m, 3), q=round(r.q, 3), e=round(r.e, 3), grade=round(r.grade, 3)))(Lg[(Lg.gid == g.game_id) & (Lg.team == t)].iloc[0])
    off = lambda k: (lambda r: dict(n=int(r.n), sr=round(float(r.sr), 3), epa=round(float(r.epa), 3), to=int(r.to)))(OFF.loc[(g.game_id, k)])
    BD[g.game_id] = dict(week=int(g.week), playoff=g.game_type != "REG", neutral=bool(g.neutral), hs=int(g.home_score), as_=int(g.away_score), line=nn(g.spread_line, 1),
        E=round(float(b["E"][i]), 3), hfa=round(float(0 if g.neutral else g.hh), 1), qb=round(float(cq_ * g.dq), 1),
        pre=[round(float(b["pre"][i, 0]), 1), round(float(b["pre"][i, 1]), 1)], post=[round(float(b["post"][i, 0]), 1), round(float(b["post"][i, 1]), 1)],
        pm=round(pm_, 1), blend=round(blend, 1), s=round(s, 3), delta=round(float(b["post"][i, 0] - b["pre"][i, 0]), 1),
        home=dict(off=off("home"), **side(g.home_team)), away=dict(off=off("away"), **side(g.away_team)))
dump(f"breakdowns_{Y}", dict(season=Y, K=round(K, 1), sd=round(sd_, 2), share=round(share, 3), play=[round(x, 2) for x in PR["play"]], pgwe=V1["pgwe"], stretch=STRETCH, games=BD))
print("breakdowns", len(BD))

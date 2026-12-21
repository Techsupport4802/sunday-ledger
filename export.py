"""Write the dashboard's data files."""
from rankings2 import *
os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
src = lambda *f: [dict(label=x, value=open(os.path.join(HERE, x)).read(), type="code", lang="python") for x in f] + [dict(label="Data", value="nflverse schedules, scores, starters, closing spreads and play-by-play")]
def dump(n, rows, *code): json.dump(dict(rows=rows, meta=src(*code)), open(os.path.join(HERE, "out", n + ".json"), "w"), allow_nan=False)
dump("rankings", [dict(team=NAMES[t], qb=qbn[t][0], qb_points=round(qbn[t][1]), record=f"{int(r.W)}-{int(r.Lo)}" + (f"-{int(r['T'])}" if r["T"] else ""), gw=int(r["Good win"]), bw=int(r["Bad win"]), gl=int(r["Good loss"]), bl=int(r["Bad loss"]), rating=round(r.rating), pred_rank=int(r.pr), resume=round(r.resume, 2), res_rank=int(r.rr)) for t, r in T.sort_values("pr").iterrows()], "engine.py", "features2.py", "model2.py", "rankings2.py")
B = L[L.label == "Bad win"].assign(gap=lambda x: x.expected - x.perf).sort_values("gap", ascending=False)
dump("flips", [dict(id=f"{g.week}-{g.team}", week=g.week, winner=NAMES[g.team], loser=NAMES[g.opp], score=f"{g.pf}-{g.pa}", stats_win=round(g.stats * 100), expected=round(g.expected * 100), gamescore=round(g.perf * 100)) for g in B.itertuples()], "engine.py", "model2.py", "rankings2.py")
dump("picks", picks, "features2.py", "model2.py", "rankings2.py")
P = pd.read_csv(os.path.join(HERE, "data", "preds2.csv")); P = P[(P.season > TUNE_LAST) & P.S.notna()]
lab = {"closing spread": "Closing spread", "v2 engine+QB only": "Version 2 (quarterbacks + margin)", "v2": "Version 2 plus four extras", "margin Elo": "Margin Elo", "v1": "Version 1", "plain Elo": "Plain Elo"}
dump("backtest", [dict(model=v, logloss=round(m["logloss"], 4), brier=round(m["brier"], 4), accuracy=round(m["acc"] * 100, 1), games=len(P)) for k, v in lab.items() for m in [metrics(P[k].values, P.S.values)]], "engine.py", "select2.py", "model2.py")
name = {"off/def early": "Early-down success, offense and defense", "off/def st": "Special teams, offense and defense", "off/def rush": "Rushing, offense and defense", "off/def pass": "Passing, offense and defense", "off/def all": "Passing and rushing combined", "off/def sack": "Sack rate, offense and defense", "rest": "Rest days", "bye": "Coming off a bye", "travel": "Travel distance", "altitude": "Denver altitude", "new coach": "New head coach", "wind": "Wind", "body_clock": "West Coast team in an early game", "division": "Division game", "QB level": "Quarterback level, on top of the change", "DB injuries": "Defensive back injuries", "OL injuries": "Offensive line injuries", "WR/TE/RB injuries": "Receiver and running back injuries", "front-seven injuries": "Front-seven injuries"}
dump("variables", [dict(variable=name[n], gain=round(g * 1000, 2), seasons=b_) for n, g, b_ in PR["solo"]], "features2.py", "select2.py")
from standings import Q
name3 = {"draft-slot QB start": "Rookie quarterbacks start by draft slot", "four speeds": "Good/bad results teach at different speeds", "flipped-game scoreboard trust": "Trust play over score in bad wins", "pay": "Roster pay, our preseason forecast", "pay_change": "Change in roster pay since last year", "rookies": "Rookie class draft value", "second_year": "Second-year class draft value", "kept": "Share of last year's roster kept", "luck": "Last season's lucky wins", "inj_snaps": "All injuries, by snaps missed", "inj_star": "All injuries, by player value", "luck_now": "This season's lucky wins", "YARDSTICK Vegas win totals": "Vegas win totals (yardstick only)"}
P3 = json.load(open(os.path.join(HERE, "params3.json")))
V = [dict(variable=name[n], gain=round(g * 1000, 2), seasons=b_) for n, g, b_ in PR["solo"]] + [dict(variable=name3[n], gain=round(g * 1000, 2), seasons=b_) for n, g, b_ in P3["results"] if n in name3]
dump("variables", sorted(V, key=lambda r: -r["gain"]), "select2.py", "v3core.py", "select3.py", "build_rosters.py")
X = pd.read_csv(os.path.join(HERE, "data", "preds3.csv")); X = X[(X.season > TUNE_LAST) & X.S.notna()]; m = metrics(X.v3.values, X.S.values)
B = json.load(open(os.path.join(HERE, "out", "backtest.json"))); r = [x for x in B["rows"] if x["model"] != "Version 3 (adds roster pay)"]
r.append(dict(model="Version 3 (adds roster pay)", logloss=round(m["logloss"], 4), brier=round(m["brier"], 4), accuracy=round(m["acc"] * 100, 1), games=len(X)))
dump("backtest", sorted(r, key=lambda x: x["logloss"]), "engine.py", "model2.py", "model3.py")
rec = lambda r: f"{int(r.W)}-{int(r.Lo)}" + (f"-{int(r['T'])}" if r["T"] else "")
sd = lambda v: "Out" if v != v else str(int(v))
dump("standings", [dict(team=NAMES[t], conf=r.conf, record=rec(r), gw=int(r["Good win"]), bw=int(r["Bad win"]), gl=int(r["Good loss"]), bl=int(r["Bad loss"]), quality=float(r.quality), change=float(r["diff"]), seed_wl=sd(r.seed_wl), seed_q=sd(r.seed_q)) for t, r in Q.assign(p=Q.quality / Q.n).sort_values(["p", "resume"], ascending=False).iterrows()], "model2.py", "rankings2.py", "standings.py")

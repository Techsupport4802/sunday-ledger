"""Does knowing which teams have nothing to play for help in the last week of the regular season?
Stakes come from the playoff simulation run before the final week (site/data/weeks_*.json).
A team has nothing to play for if it's eliminated, or if its playoff spot, division and bye/1 seed are all settled.
Tuned on 2010-18, tested on 2019+. Rule set first: adopt only if final-week log loss is lower over 2019+ and lower in at least 4 of 7 seasons."""
import json
from scipy.optimize import minimize_scalar
from model2 import *
d = load2(); b = build(d); d["E"] = b["E"]; S = d.S.values
settled = lambda x: x < .005 or x > .995
stake = {}
for y in range(2010, int(d[d.S.notna()].season.max()) + 1):
    W = json.load(open(f"site/data/weeks_{y}.json"))["weeks"]; last = int(d[(d.season == y) & (d.game_type == "REG")].week.max())
    snap = [w for w in W if w["w"] == last - 1 and "odds" in w]
    if not snap: continue
    for t, (po, div, bye, *_ ) in snap[0]["odds"].items():
        stake[(y, t)] = 0 if po < .005 or (po > .995 and settled(div) and settled(bye)) else 1
fw = d[(d.game_type == "REG") & d.S.notna() & (d.week == d.groupby("season").week.transform(lambda w: w[d.loc[w.index, "game_type"] == "REG"].max()))].copy()
fw["sh"] = [stake.get((y, t), 1) for y, t in zip(fw.season, fw.home_team)]; fw["sa"] = [stake.get((y, t), 1) for y, t in zip(fw.season, fw.away_team)]
fw["x"] = fw.sh - fw.sa; fw = fw[fw.S != .5]
lg = np.log(fw.E / (1 - fw.E)); s_ = fw.S.values
L = lambda p: -(s_ * np.log(p) + (1 - s_) * np.log(1 - p))
pr = lambda b_: 1 / (1 + np.exp(-(lg + b_ * fw.x)))
tr = (fw.season <= 2018).values; te = ~tr
beta = minimize_scalar(lambda b_: L(pr(b_))[tr].mean(), bounds=(-3, 3), method="bounded").x
print(f"final-week games: tune {tr.sum()}, test {te.sum()}; games where only one side has something to play for: {(fw.x != 0).sum()}")
print("fitted stakes effect", round(beta, 3), "(log odds for the team with something to play for)")
P = pr(beta); rows = []
for y in sorted(fw.season[te].unique()):
    m = (fw.season == y).values
    rows.append(dict(season=y, games=int(m.sum()), mismatched=int((fw.x[m] != 0).sum()), ll_model=L(fw.E.values)[m].mean(), ll_new=L(P.values)[m].mean(),
                     right_model=int(((fw.E.values > .5) == (s_ > .5))[m].sum()), right_new=int(((P.values > .5) == (s_ > .5))[m].sum()), right_vegas=int(((fw.spread_line.values > 0) == (s_ > .5))[m].sum())))
R = pd.DataFrame(rows); print(R.round(4).to_string(index=False))
gain = L(fw.E.values)[te].mean() - L(P.values)[te].mean(); better = int((R.ll_new < R.ll_model).sum())
print(f"test: log loss gain {gain:+.4f}, better in {better} of {len(R)} seasons -> adopt: {gain > 0 and better >= 4}")
m = te & (fw.x != 0).values; print("test games with mismatched stakes:", m.sum(), "team with something to play for won", round(float(((fw.x > 0) == (fw.S > .5))[m].mean()), 3))
m = tr & (fw.x != 0).values; print("tune games with mismatched stakes:", m.sum(), "team with something to play for won", round(float(((fw.x > 0) == (fw.S > .5))[m].mean()), 3))

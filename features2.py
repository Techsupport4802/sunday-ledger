"""Pregame features for version two. Everything for a game uses only earlier games,
plus facts known before kickoff (starters, rest, coaches, injury report, location)."""
import numpy as np, pandas as pd
from math import radians, sin, cos, asin, sqrt
from engine import *
STATS = ["pass", "rush", "sack", "early", "st"]
LOC = dict(ARI=(33.5,-112.3,-7),ATL=(33.8,-84.4,-5),BAL=(39.3,-76.6,-5),BUF=(42.8,-78.8,-5),CAR=(35.2,-80.9,-5),CHI=(41.9,-87.6,-6),CIN=(39.1,-84.5,-5),CLE=(41.5,-81.7,-5),DAL=(32.7,-97.1,-6),DEN=(39.7,-105,-7),DET=(42.3,-83,-5),GB=(44.5,-88.1,-6),HOU=(29.7,-95.4,-6),IND=(39.8,-86.2,-5),JAX=(30.3,-81.6,-5),KC=(39,-94.5,-6),LA=(33.95,-118.3,-8),LAC=(33.95,-118.3,-8),LV=(36.1,-115.2,-8),MIA=(26,-80.2,-5),MIN=(45,-93.3,-6),NE=(42.1,-71.3,-5),NO=(30,-90.1,-6),NYG=(40.8,-74.1,-5),NYJ=(40.8,-74.1,-5),PHI=(39.9,-75.2,-5),PIT=(40.4,-80,-5),SEA=(47.6,-122.3,-8),SF=(37.4,-122,-8),TB=(28,-82.5,-5),TEN=(36.2,-86.8,-6),WAS=(38.9,-76.9,-5),OAK=(37.75,-122.2,-8),SD=(32.8,-117.1,-8),STL=(38.6,-90.2,-6))
def miles(a, b):
    (p, l, _), (q, m, _) = LOC[a], LOC[b]; p, l, q, m = map(radians, (p, l, q, m))
    return 7918 * asin(sqrt(sin((q-p)/2)**2 + cos(p)*cos(q)*sin((m-l)/2)**2))

def load2():
    d = load(); g = pd.read_csv(os.path.join(HERE, "data", "games.csv"), low_memory=False)
    g["ho"], g["ao"] = g.home_team, g.away_team
    return d.merge(g[["game_id","ho","ao","home_rest","away_rest","div_game","roof","wind","home_qb_id","away_qb_id","home_qb_name","away_qb_name","home_coach","away_coach"]], on="game_id", how="left", validate="1:1")

def unit_ratings(d, stat, a, carry):
    """Opponent-adjusted offense and defense ratings, updated game by game."""
    u = pd.read_csv(os.path.join(HERE, "data", "units.csv")).set_index(["game_id", "posteam"])[stat].to_dict()
    O, D, seen, mu = {}, {}, {}, float(np.mean([v for k, v in u.items() if k[0] < "2010" and v == v]))
    out = np.zeros((len(d), 4)); err = np.full(len(d), np.nan)
    for i, (gid, h, w, y) in enumerate(zip(d.game_id, d.home_team, d.away_team, d.season)):
        for t in (h, w):
            if seen.get(t) != y: O[t] = carry * O.get(t, 0); D[t] = carry * D.get(t, 0); seen[t] = y
        out[i] = O[h], D[h], O[w], D[w]
        yh, ya = u.get((gid, h), np.nan), u.get((gid, w), np.nan)
        if yh == yh and ya == ya:
            eh, ea = yh - mu - O[h] - D[w], ya - mu - O[w] - D[h]
            O[h] += a * eh; D[w] += a * eh; O[w] += a * ea; D[h] += a * ea
            mu += .002 * (eh + ea); err[i] = eh ** 2 + ea ** 2
    return out, err

def tuned_units(d, stat, grid=((.04,.06,.08,.1,.13), (.3,.5,.7))):
    m = d.season.between(TUNE_FIRST, TUNE_LAST).values
    best = min(((np.nanmean(unit_ratings(d, stat, a, c)[1][m]), a, c) for a in grid[0] for c in grid[1]))
    return unit_ratings(d, stat, *best[1:])[0], best

def qb_ratings(d, prior_n, prior, decay, memory, pdef):
    """Starter's shrunken EPA per dropback (opponent adjusted), and how far it sits from
    the quarterback play the team's rating has already absorbed."""
    q = pd.read_csv(os.path.join(HERE, "data", "qbs.csv")); lines = {}
    for g, t, i, s, n in q.itertuples(index=False): lines.setdefault((g, t), []).append((i, s, n))
    S, N, base = {}, {}, {}; val = lambda i: (prior_n * prior + S.get(i, 0)) / (prior_n + N.get(i, 0))
    lvl, chg = np.zeros((len(d), 2)), np.zeros((len(d), 2)); e = np.full(len(d), np.nan); lg = .05
    for k, (gid, h, w, hq, wq) in enumerate(zip(d.game_id, d.home_team, d.away_team, d.home_qb_id, d.away_qb_id)):
        for j, (t, i) in enumerate(((h, hq), (w, wq))):
            v = val(i) if i == i else base.get(t, prior)
            lvl[k, j] = v; chg[k, j] = v - base.get(t, v)
        se = []
        for j, (t, i) in enumerate(((h, hq), (w, wq))):
            L = lines.get((gid, t))
            if not L: continue
            adj = pdef[k, 1 - j] * .9                        # opposing pass defense
            for i2, s, n in L:
                if i2 == i and n >= 10: se.append(n * (s / n - lg - adj - val(i)) ** 2)
            pre = {i2: val(i2) for i2, _, _ in L}; tot = sum(n for *_, n in L)
            played = sum(pre[i2] * n for i2, _, n in L) / tot
            base[t] = played if t not in base else base[t] + memory * (played - base[t])
            for i2, s, n in L: S[i2] = S.get(i2, 0) * decay + s - n * (lg + adj); N[i2] = N.get(i2, 0) * decay + n
        if se: e[k] = np.mean(se)
    return lvl, chg, e

def situational(d):
    f = pd.DataFrame(index=d.index); neu = d.neutral.values == 1
    hr, ar = d.home_rest.clip(4, 14), d.away_rest.clip(4, 14)
    wk1 = d.week == 1
    f["rest"] = np.where(wk1, 0, (hr - ar).clip(-7, 7)); f["bye"] = np.where(wk1, 0, (hr >= 13).astype(int) - (ar >= 13).astype(int))
    f["division"] = np.where(neu, 0, d.div_game)
    f["travel"] = np.where(neu, 0, [miles(a, h) / 1000 for h, a in zip(d.ho, d.ao)])
    hour = pd.to_numeric(d.gametime.astype(str).str[:2], errors="coerce").fillna(13)
    tz = np.array([LOC[h][2] - LOC[a][2] for h, a in zip(d.ho, d.ao)])
    f["body_clock"] = np.where(neu, 0, ((tz >= 2) & (hour <= 13)).astype(int))
    f["altitude"] = np.where(neu, 0, (d.ho == "DEN").astype(int))
    coach, new, n = {}, np.zeros((len(d), 2)), {}
    for i, r in enumerate(zip(d.home_team, d.away_team, d.home_coach, d.away_coach, d.season)):
        for j in (0, 1):
            t, c, y = r[j], r[j + 2], r[4]; k = (t, y); n[k] = n.get(k, 0) + 1
            if c == c: new[i, j] = float(coach.get((t, y - 1), c) != c) * max(0, 1 - (n[k] - 1) / 8); coach[(t, y)] = c
    f["nc_h"], f["nc_a"] = new.T
    inj = pd.read_csv(os.path.join(HERE, "data", "injload.csv")).set_index(["season", "week", "team"])
    for c in ("ol", "skill", "db", "front"):
        x = inj[c].to_dict()
        f["inj_" + c] = [x.get((s, w, h), 0) - x.get((s, w, a), 0) for s, w, h, a in zip(d.season, d.week, d.home_team, d.away_team)]
    f["wind"] = pd.to_numeric(d.wind, errors="coerce").fillna(0).clip(0, 30)
    return f

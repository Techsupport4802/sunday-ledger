"""Good Win / Bad Win / Good Loss / Bad Loss ratings for the NFL.

game score = w * result + (1 - w) * postgame win expectancy
new rating = old rating + K * (game score - expected score)
"""
import os
import numpy as np, pandas as pd
from math import log
from sklearn.linear_model import LogisticRegression

HERE = os.path.dirname(os.path.abspath(__file__))
TUNE_FIRST, TUNE_LAST = 2010, 2018      # 2006-09 is burn-in, 2019 onward is held out

def load():
    d = pd.read_csv(os.path.join(HERE, "data", "features.csv"))
    d["neutral"] = (d.location == "Neutral").astype(int)
    # a game can have a final score hours before its play-by-play is posted: treat it as unplayed until the stats arrive
    late = d.result.notna() & (d.epa_all.isna() | d.sr_all.isna())
    if late.any(): print("waiting on play-by-play for", d.game_id[late].tolist())
    d.loc[late, ["result", "home_score", "away_score"]] = np.nan
    d["S"] = np.where(d.result > 0, 1.0, np.where(d.result < 0, 0.0, 0.5))
    d.loc[d.result.isna(), "S"] = np.nan
    return d

def fit_pgwe(d, tag="all", turnover_weight=0.5):
    """Win expectancy from how a game was played. Fitted through 2018 only.
    turnover_weight scales the fitted turnover effect (0 = ignore, 1 = full)."""
    cols = [f"sr_{tag}", f"epa_nt_{tag}", "to_all"]
    tr = d[(d.season <= TUNE_LAST) & d.result.notna() & (d.result != 0)]
    sd = tr[cols].std()
    m = LogisticRegression(C=1e3, fit_intercept=False).fit(tr[cols] / sd, (tr.result > 0).astype(int))
    c = m.coef_[0] * np.array([1, 1, turnover_weight])
    return 1 / (1 + np.exp(-((d[cols] / sd).values @ c))), dict(zip(cols, (c / sd).round(4)))

def expect(diff):
    return 1 / (1 + 10 ** (-diff / 400))

def rolling_hfa(d, years=4):
    """Home edge in Elo points, from the previous `years` seasons only."""
    g = d[d.result.notna() & (d.neutral == 0)]
    out = {}
    for y in d.season.unique():
        p = g[(g.season < y) & (g.season >= y - years)].S.mean()
        out[y] = 400 * np.log10(p / (1 - p)) if p == p else 55.0
    return d.season.map(out).values

def run(d, score, K, carry, hfa, margin_mult=False, adj=None):
    """One chronological pass. Every prediction is made before that game's update."""
    R, seen = {}, {}
    if adj is None: adj = np.zeros(len(d))
    pre = np.empty((len(d), 2)); post = np.empty((len(d), 2)); E = np.empty(len(d))
    for i, (h, a, y, n, s, res, hf, aj) in enumerate(zip(d.home_team, d.away_team, d.season, d.neutral, score, d.result, hfa, adj)):
        for t in (h, a):
            if seen.get(t) != y:
                R[t] = 1500 + carry * (R.get(t, 1500) - 1500); seen[t] = y
        rh, ra = R[h], R[a]
        diff = rh - ra + (0 if n else hf) + aj
        e = 1 / (1 + 10 ** (-diff / 400))
        pre[i] = rh, ra; E[i] = e
        if s == s:                                # skip unplayed games
            k = K
            if margin_mult:
                wd = diff if res > 0 else -diff if res < 0 else 0
                k *= log(abs(res) + 1) * 2.2 / (wd * .001 + 2.2)
            delta = k * (s - e)
            R[h] = rh + delta; R[a] = ra - delta
        post[i] = R[h], R[a]
    return E, pre, post, R

def metrics(p, S):
    p = np.clip(p, 1e-6, 1 - 1e-6); dec = S != .5
    return dict(logloss=-(S * np.log(p) + (1 - S) * np.log(1 - p)).mean(), brier=((p - S) ** 2).mean(),
                acc=((p > .5) == (S > .5))[dec].mean())

def solve_season(d, score, hfa, prior_sd=120.0):
    """Re-grade a whole season at once, so opponents count as what they turned out to be."""
    teams = sorted(set(d.home_team) | set(d.away_team)); ix = {t: i for i, t in enumerate(teams)}
    h, a = d.home_team.map(ix).values, d.away_team.map(ix).values
    X = np.zeros((len(d), len(teams))); X[np.arange(len(d)), h] = 1; X[np.arange(len(d)), a] = -1
    k = np.log(10) / 400; off = np.where(d.neutral == 1, 0, hfa); r = np.zeros(len(teams))
    for _ in range(50):
        e = expect(X @ r + off)
        g = k * X.T @ (score - e) - r / prior_sd ** 2
        H = (X * (k * k * e * (1 - e))[:, None]).T @ X + np.eye(len(teams)) / prior_sd ** 2
        step = np.linalg.solve(H, g); r += step
        if np.abs(step).max() < 1e-8: break
    return dict(zip(teams, 1500 + r))

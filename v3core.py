"""Version three engine. Every result is one of four kinds, and each kind teaches the model at its own speed."""
import json
from numba import njit
from math import erf
from features2 import *
from build_rosters import slot
V1 = json.load(open(os.path.join(HERE, "params.json")))["GWBL"]; V2 = json.load(open(os.path.join(HERE, "params2.json")))
@njit(cache=True)
def engine(h, a, season_new_h, season_new_a, zh, za, res, play, perf, S, off, G, nT, K, carry, sh, sd, cz, cg):
    """K: speeds for good win, bad win, good loss, bad loss. sh: weight on play over scoreboard (normal, flipped games)."""
    n = len(h); R = np.full(nT, 1500.0); E = np.empty(n); pre = np.empty((n, 2)); kind = np.zeros(n, np.int64)
    for i in range(n):
        for t, new, z in ((h[i], season_new_h[i], zh[i]), (a[i], season_new_a[i], za[i])):
            if new: R[t] = 1500 + carry * (R[t] - 1500) + (z * cz).sum()
        pre[i, 0] = R[h[i]]; pre[i, 1] = R[a[i]]
        e = 1 / (1 + 10 ** (-(R[h[i]] - R[a[i]] + off[i] + (G[i] * cg).sum()) / 400)); E[i] = e
        if S[i] != S[i]: continue
        flip = (S[i] == 1 and perf[i] < e) or (S[i] == 0 and perf[i] > e); kind[i] = 2 if flip else 1
        w = sh[1] if flip else sh[0]
        d = .5 * (1 + erf(((1 - w) * res[i] + w * play[i]) / sd / 1.4142135623730951)) - e
        if S[i] == .5: kh = ka = (K[0] + K[3]) / 2
        else:
            kw, kl = (K[1], K[2]) if flip else (K[0], K[3]); kh, ka = (kw, kl) if S[i] == 1 else (kl, kw)
        R[h[i]] += kh * d; R[a[i]] -= ka * d
    return E, pre, R, kind

def qb_v3(d, n0, a0, b0, decay, memory, pdef):
    """Like version two, but a quarterback's starting value depends on his draft slot: a0 + b0 * slot."""
    ds = pd.read_csv(os.path.join(HERE, "data", "draftslot.csv")).set_index("gsis_id").draft_pick.to_dict()
    pick = lambda i: ds.get(i, np.nan)
    q = pd.read_csv(os.path.join(HERE, "data", "qbs.csv")); lines = {}
    for g, t, i, s, n in q.itertuples(index=False): lines.setdefault((g, t), []).append((i, s, n))
    S, N, base, pr = {}, {}, {}, {}
    def val(i):
        if i not in pr: p = pick(i); pr[i] = a0 + b0 * slot(p if p == p else 260)
        return (n0 * pr[i] + S.get(i, 0)) / (n0 + N.get(i, 0))
    chg = np.zeros((len(d), 2)); e = np.full(len(d), np.nan); lg = .05
    for k, (gid, h, w, hq, wq) in enumerate(zip(d.game_id, d.home_team, d.away_team, d.home_qb_id, d.away_qb_id)):
        se = []
        for j, (t, i) in enumerate(((h, hq), (w, wq))):
            v = val(i) if i == i else base.get(t, 0.); chg[k, j] = v - base.get(t, v)
        for j, (t, i) in enumerate(((h, hq), (w, wq))):
            L = lines.get((gid, t))
            if not L: continue
            adj = pdef[k, 1 - j] * .9
            for i2, s, n in L:
                if i2 == i and n >= 10: se.append(n * (s / n - lg - adj - val(i)) ** 2)
            played = sum(val(i2) * n for i2, _, n in L) / sum(n for *_, n in L)
            base[t] = base.get(t, played) + memory * (played - base.get(t, played))
            for i2, s, n in L: S[i2] = S.get(i2, 0) * decay + s - n * (lg + adj); N[i2] = N.get(i2, 0) * decay + n
        if se: e[k] = np.mean(se)
    return chg, e

ZN = ["pay", "pay_change", "rookies", "second_year", "kept", "luck"]; GN = ["qb", "inj_snaps", "inj_star", "luck_now"]
def inputs(d, qp):
    """qp: quarterback settings (n0, a0, b0, decay, memory)."""
    u = unit_ratings(d, "pass", *V2["units"]["pass"])[0]; chg, err = qb_v3(d, *qp, np.column_stack([u[:, 1], u[:, 3]]))
    q, _ = fit_pgwe(d, V1["tag"], V1["turnover_weight"]); perf = V1["w"] * d.S.values + (1 - V1["w"]) * q
    # last season's luck: wins beyond what each team's play earned, per game
    L = pd.concat([pd.DataFrame(dict(season=d.season, team=d.home_team, x=d.S - q)), pd.DataFrame(dict(season=d.season, team=d.away_team, x=q - d.S))]).dropna()
    L = L.groupby(["season", "team"]).x.mean().reset_index(); L["season"] += 1
    r = pd.read_csv(os.path.join(HERE, "data", "rostervalue.csv")).sort_values(["team", "season"]); r["pay_change"] = r.groupby("team").pay.diff()
    r = r.rename(columns=dict(rook="rookies", soph="second_year")).merge(L.rename(columns=dict(x="luck")), on=["season", "team"], how="left")
    for c in ZN: r[c] = r.groupby("season")[c].transform(lambda x: (x - x.mean()) / (x.std() + 1e-9))
    Z = r.fillna(0).set_index(["season", "team"])[ZN]; z = {k: v for k, v in zip(Z.index, Z.values)}; zero = np.zeros(len(ZN))
    inj = pd.read_csv(os.path.join(HERE, "data", "injvalue.csv")).set_index(["season", "week", "team"]); s0, s1 = inj.snaps.to_dict(), inj.star.to_dict()
    teams = sorted(set(d.home_team) | set(d.away_team)); ix = {t: i for i, t in enumerate(teams)}; seen = {}; new = np.zeros((len(d), 2), np.bool_)
    for i, (h, a, y) in enumerate(zip(d.home_team, d.away_team, d.season)):
        for j, t in enumerate((h, a)): new[i, j] = seen.get(t) != y; seen[t] = y
    get = lambda m: np.array([m.get((y, w, h), 0) - m.get((y, w, a), 0) for y, w, h, a in zip(d.season, d.week, d.home_team, d.away_team)], float)
    run_, now = {}, np.zeros((len(d), 2))             # this season's luck so far, shrunk by games played
    for i, (h, a, y, s_, q_) in enumerate(zip(d.home_team, d.away_team, d.season, d.S, q)):
        for j, t in enumerate((h, a)): x = run_.get((y, t), (0, 0)); now[i, j] = x[0] / (x[1] + 4)
        if s_ == s_:
            for t, l in ((h, s_ - q_), (a, q_ - s_)): x = run_.get((y, t), (0, 0)); run_[(y, t)] = (x[0] + l, x[1] + 1)
    G = np.column_stack([chg[:, 0] - chg[:, 1], get(s0), get(s1), 10 * (now[:, 0] - now[:, 1])])
    return dict(h=d.home_team.map(ix).values.astype(np.int64), a=d.away_team.map(ix).values.astype(np.int64), season_new_h=new[:, 0], season_new_a=new[:, 1],
        zh=np.array([z.get((y, t), zero) for y, t in zip(d.season, d.home_team)]), za=np.array([z.get((y, t), zero) for y, t in zip(d.season, d.away_team)]),
        res=d.result.values.astype(float), play=d[["sr_all", "epa_nt_all"]].values @ np.array(V2["play"]), perf=perf, S=d.S.values.astype(float),
        off=np.where(d.neutral == 1, 0, rolling_hfa(d)).astype(float), G=G, nT=len(teams)), err, dict(teams=teams, chg=chg, q=q, perf=perf)

"""Weekly snapshots (rankings after every week since 2006) and playoff odds, for the website.
Imported by export_site.py. Every snapshot uses only games played by that week."""
import numpy as np, pandas as pd
DIV = {"AFC East": "BUF MIA NE NYJ", "AFC North": "BAL CIN CLE PIT", "AFC South": "HOU IND JAX TEN", "AFC West": "DEN KC LV LAC",
       "NFC East": "DAL NYG PHI WAS", "NFC North": "CHI DET GB MIN", "NFC South": "ATL CAR NO TB", "NFC West": "ARI LA SF SEA"}
TEAM_DIV = {t: k for k, v in DIV.items() for t in v.split()}
LABEL = {19: "Wild Card", 20: "Divisional", 21: "Conference", 22: "Super Bowl"}
N_SIM = 10000

def power_after(d, b, cq, y, mask):
    """Each team's rating going into its next game after the games in `mask`, with that game's starting QB."""
    out = {}; idx = np.where((d.season == y).values)[0]; played = set(np.where(mask)[0])
    for i in idx:                                   # last finished game per team
        if i in played:
            out[d.home_team.iat[i]] = b["post"][i, 0]; out[d.away_team.iat[i]] = b["post"][i, 1]
    nxt = {}
    for i in idx:
        if i in played: continue
        for j, t in enumerate((d.home_team.iat[i], d.away_team.iat[i])):
            if t not in nxt: nxt[t] = b["pre"][i, j] + cq * b["chg"][i, j]
    for t in set(out) | set(nxt): out[t] = nxt.get(t, out.get(t))
    return out

def sim_odds(teams, rating, hfa, played, remaining, y, rng, detail=False):
    """Simulates the rest of the regular season and the playoffs. Ties broken at random (the real tiebreakers are simplified)."""
    T = sorted(teams); ix = {t: i for i, t in enumerate(T)}; n = len(T); N = N_SIM
    R = np.array([rating[t] for t in T]); frac = len(remaining) / max(1, len(remaining) + len(played))
    Rn = R[None, :] + rng.normal(0, 25 + 45 * frac, (N, n))
    wins = np.zeros((N, n))
    for h, a, s in played: wins[:, ix[h]] += s; wins[:, ix[a]] += 1 - s
    if len(remaining):
        H = np.array([ix[h] for h, a, _ in remaining]); A = np.array([ix[a] for h, a, _ in remaining]); off = np.array([0 if r[2] else hfa for r in remaining])
        p = 1 / (1 + 10 ** (-(Rn[:, H] - Rn[:, A] + off) / 400)); hw = rng.random(p.shape) < p
        np.add.at(wins.T, H, hw.T); np.add.at(wins.T, A, (~hw).T)
    score = wins + rng.random((N, n)) * 0.01
    made = np.zeros((N, n), bool)   # who made the playoffs in each simulation
    nseed = 7 if y >= 2020 else 6
    res = {k: np.zeros(n) for k in ("playoffs", "division", "bye", "conf", "title", "divround", "confgame")}
    seedc = np.zeros((n, nseed))   # how often each team lands each seed
    champs = []
    for conf in ("AFC", "NFC"):
        divs = [k for k in DIV if k.startswith(conf)]; members = [ix[t] for k in divs for t in DIV[k].split()]
        winners = np.stack([np.array([ix[t] for t in DIV[k].split()])[np.argmax(score[:, [ix[t] for t in DIV[k].split()]], axis=1)] for k in divs], 1)
        ws = np.take_along_axis(score, winners, 1); winners = np.take_along_axis(winners, np.argsort(-ws, 1), 1)
        sc = score.copy(); mm = np.ones((N, n), bool); mm[:, members] = False
        sc[mm] = -1; np.put_along_axis(sc, winners, -1, 1)
        wild = np.argsort(-sc, 1)[:, :nseed - 4]; seeds = np.concatenate([winners, wild], 1)   # N x nseed, team index by seed
        for k, arr in (("playoffs", seeds), ("division", winners)): np.add.at(res[k], arr.ravel(), 1)
        for k in range(nseed): np.add.at(seedc[:, k], seeds[:, k], 1)
        np.put_along_axis(made, seeds, True, 1)
        nb = 1 if nseed == 7 else 2; np.add.at(res["bye"], seeds[:, :nb].ravel(), 1)
        def game(sa, sb, neutral=False):    # sa, sb: seed numbers (0-based); lower seed number hosts
            ta = np.take_along_axis(seeds, sa[:, None], 1)[:, 0]; tb = np.take_along_axis(seeds, sb[:, None], 1)[:, 0]
            pa = 1 / (1 + 10 ** (-(Rn[np.arange(N), ta] - Rn[np.arange(N), tb] + (0 if neutral else hfa)) / 400))
            return np.where(rng.random(N) < pa, sa, sb)
        z = lambda k: np.full(N, k)
        wc = [game(z(1), z(6)), game(z(2), z(5)), game(z(3), z(4))] if nseed == 7 else [game(z(2), z(5)), game(z(3), z(4))]
        alive = np.sort(np.stack(([z(0)] if nseed == 7 else [z(0), z(1)]) + wc, 1), 1)   # 4 seeds left, sorted
        np.add.at(res["divround"], np.take_along_axis(seeds, alive, 1).ravel(), 1)
        d1 = game(alive[:, 0], alive[:, 3]); d2 = game(alive[:, 1], alive[:, 2])
        np.add.at(res["confgame"], np.take_along_axis(seeds, np.stack([d1, d2], 1), 1).ravel(), 1)
        cc = game(np.minimum(d1, d2), np.maximum(d1, d2))
        champ = np.take_along_axis(seeds, cc[:, None], 1)[:, 0]; np.add.at(res["conf"], champ, 1); champs.append(champ)
    a, c = champs; pa = 1 / (1 + 10 ** (-(Rn[np.arange(N), a] - Rn[np.arange(N), c]) / 400))
    np.add.at(res["title"], np.where(rng.random(N) < pa, a, c), 1)
    odds = {t: [round(float(res[k][ix[t]] / N), 3) for k in ("playoffs", "division", "bye", "conf", "title")] for t in T}
    if not detail: return odds
    ifwin = {}   # each team's playoff chance if it wins / loses its next game
    if len(remaining):
        for j, (h, a, _) in enumerate(remaining):
            for t, won in ((h, hw[:, j]), (a, ~hw[:, j])):
                if t in ifwin or not won.any() or won.all(): continue
                ifwin[t] = [round(float(made[won, ix[t]].mean()), 3), round(float(made[~won, ix[t]].mean()), 3), a if t == h else h, t == h]
    return odds, dict(ifwin=ifwin, seeds={t: [round(float(x / N), 3) for x in seedc[ix[t]]] for t in T},
                      rounds={t: [round(float(res[k][ix[t]] / N), 3) for k in ("playoffs", "divround", "confgame", "conf", "title")] for t in T})

def season_weeks(d, b, cq, y, grades_fn, rng, odds=True, detail=False):
    """grades_fn(mask) -> {team: average game grade}. Returns the list of weekly snapshots for season y."""
    s = d[d.season == y]; pl = s.S.notna(); reg = s.game_type == "REG"
    weeks = sorted(s[pl].week.unique()); last_reg = int(s[reg].week.max()); out = []; prev = None
    hfa = float(b["hfa"][s.index[0]])
    po_weeks = sorted(s[s.game_type != "REG"].week.unique()); lab = {int(w): n for w, n in zip(po_weeks, ("Wild Card", "Divisional", "Conference", "Super Bowl"))}   # playoffs were weeks 18-21 before 2021
    for w in weeks:
        m = np.zeros(len(d), bool); m[s.index[(s.week <= w) & pl]] = True
        pw = power_after(d, b, cq, y, m); g = grades_fn(m); g = {t: g.get(t, 0.0) for t in pw}   # a team with no games yet (2017 hurricane week) sits at average
        r = d[m & (d.game_type == "REG").values]; rec = {}
        for h, a, S in zip(r.home_team, r.away_team, r.S):
            for t, v in ((h, S), (a, 1 - S)): x = rec.setdefault(t, [0, 0, 0]); x[0 if v == 1 else 1 if v == 0 else 2] += 1
        pr = pd.Series(pw).rank(ascending=False, method="first").astype(int); gr = pd.Series(g).rank(ascending=False, method="first").astype(int)
        teams = {t: [round(float(pw[t])), int(pr[t]), round(float(g[t]), 3), int(gr[t]), *rec.get(t, [0, 0, 0])] for t in pw}
        snap = dict(w=int(w), label=lab.get(int(w), f"Week {int(w)}"), partial=bool((s.week == w).any() and not s[s.week == w].S.notna().all()), teams=teams)
        if odds and w < last_reg:
            done = [(h, a, S) for h, a, S in zip(r.home_team, r.away_team, r.S)]
            left = s[reg & ~((s.week <= w) & pl)]
            snap["odds"], det = sim_odds(list(pw), pw, hfa, done, [(h, a, bool(n)) for h, a, n in zip(left.home_team, left.away_team, left.neutral)], y, rng, detail=True)
            if detail: snap.update(det)   # seed and round chances: kept for the current season only, to keep old files small
        out.append(snap)
    return out

"""Our own player and roster values: pay share, draft slot and last season's luck."""
import os, sys, urllib.request
import numpy as np, pandas as pd
from build_extras import REN, norm, grp
from build_features import DATA, FIRST, LAST
R = "https://github.com/nflverse/nflverse-data/releases/download/"
refresh = "--refresh" in sys.argv
def get(path, name, force=False):
    p = os.path.join(DATA, name)
    if force or not os.path.exists(p): urllib.request.urlretrieve(R + path, p)
    return p
slot = lambda pick: np.exp(-(np.clip(pick, 1, 260) - 1) / 60)          # 1.00 for the first pick, 0.36 at 61, 0.01 at 260
def main():
    pl = pd.read_csv(get("players/players.csv", "players.csv", refresh), low_memory=False, usecols=["gsis_id", "draft_pick", "draft_year", "rookie_season", "display_name", "position"]).dropna(subset=["gsis_id"]).drop_duplicates("gsis_id").set_index("gsis_id")
    pl[["draft_pick", "rookie_season"]].to_csv(os.path.join(DATA, "draftslot.csv"))
    c = pd.read_parquet(get("contracts/historical_contracts.parquet", "contracts.parquet", refresh), columns=["gsis_id", "year_signed", "years", "apy_cap_pct"]).dropna(subset=["gsis_id", "apy_cap_pct"])
    c = c[c.year_signed > 1990].sort_values(["year_signed", "apy_cap_pct"])
    prev, rows, vals, lastteam = None, [], [], {}
    for y in range(FIRST - 1, LAST + 1):
        w = pd.read_csv(get(f"weekly_rosters/roster_weekly_{y}.csv", f"rw_{y}.csv", refresh and y == LAST), low_memory=False, usecols=["season", "team", "position", "status", "full_name", "gsis_id", "week"])
        w["team"] = w.team.replace(REN); w1 = w[(w.week == w.week.min()) & w.gsis_id.notna() & w.status.isin(["ACT", "RES", "INA", "PUP", "SUS", "EXE"])].drop_duplicates(["team", "gsis_id"])
        allw = w[w.gsis_id.notna()].drop_duplicates("gsis_id")
        # contracts known by the season; a deal signed in the season's own year counts for a player new to the team,
        # but not if he was already on this team, since that could be an extension signed during the season
        stay = set(allw.gsis_id[[lastteam.get(i) == t for i, t in zip(allw.gsis_id, allw.team)]])
        k = c[(c.year_signed < y) | ((c.year_signed == y) & ~c.gsis_id.isin(stay))].drop_duplicates("gsis_id", keep="last").set_index("gsis_id")
        def value(d):
            pay = d.gsis_id.map(k.apy_cap_pct).fillna(0) * np.where(y >= d.gsis_id.map(k.year_signed + k.years + 1).fillna(0), .5, 1)
            exp = y - d.gsis_id.map(pl.rookie_season); ds = slot(d.gsis_id.map(pl.draft_pick).fillna(260))
            return pay, exp, ds
        pay, exp, ds = value(allw); g = allw.position.map(grp)
        vals.append(pd.DataFrame(dict(season=y, n=allw.full_name.map(norm), gsis_id=allw.gsis_id, g=g, value=np.maximum(pay / .08, np.where(exp <= 3, ds, 0)).clip(0, 2))))
        pay, exp, ds = value(w1); nq = (w1.position != "QB").values; T = pd.DataFrame(dict(team=w1.team, id=w1.gsis_id, pay=pay * nq, rook=ds * (exp == 0) * nq, soph=ds * (exp == 1) * nq))
        a = T.groupby("team")[["pay", "rook", "soph"]].sum(); ids = {t: dict(zip(x.id, x.pay + .002)) for t, x in T.groupby("team")}
        for t, r in a.iterrows():
            rec = dict(season=y, team=t, pay=r.pay, rook=r.rook, soph=r.soph, n=len(ids[t]))
            if prev is not None and t in prev:
                old = prev[t]; rec["kept"] = sum(v for i, v in old.items() if i in ids[t]) / sum(old.values())
            rows.append(rec)
        prev = ids; lastteam = dict(zip(allw.gsis_id, allw.team))
    r = pd.DataFrame(rows); r.to_csv(os.path.join(DATA, "rostervalue.csv"), index=False); V = pd.concat(vals); V.to_csv(os.path.join(DATA, "playervalue.csv"), index=False)
    # injury load again, but each missing player counts by his value as well as his snaps
    out = []
    for y in range(2013, LAST + 1):
        inj = pd.read_csv(os.path.join(DATA, f"injuries_{y}.csv"), low_memory=False); sn = pd.read_csv(os.path.join(DATA, f"snap_counts_{y}.csv"))
        for d in (inj, sn): d["team"] = d.team.replace(REN)
        sn["n"] = sn.player.map(norm); sn["pct"] = sn[["offense_pct", "defense_pct"]].max(axis=1)
        inj = inj[inj.report_status.isin(["Out", "Doubtful"]) & (inj.position != "QB")].copy(); inj["n"] = inj.full_name.map(norm)
        val = V[V.season == y].drop_duplicates("gsis_id").set_index("gsis_id").value.to_dict()
        piv = {t: g.pivot_table(index="n", columns="week", values="pct", aggfunc="max").fillna(0) for t, g in sn.groupby("team")}
        for (t, w), g in inj.groupby(["team", "week"]):
            if t not in piv: continue
            prv = [x for x in sorted(piv[t].columns) if x < w][-4:]
            if not prv: continue
            sh = piv[t][prv].mean(axis=1); s0 = s1 = 0.0
            for n, i in {(a, b) for a, b in zip(g.n, g.gsis_id)}:
                if n in sh.index: s0 += sh[n]; s1 += sh[n] * val.get(i, 0)
            out.append(dict(season=y, week=w, team=t, snaps=s0, star=s1))
    pd.DataFrame(out).to_csv(os.path.join(DATA, "injvalue.csv"), index=False)
    print(r.groupby("season")[["pay", "rook", "soph", "kept", "n"]].mean().round(2).to_string()); print(pd.DataFrame(out).groupby("season")[["snaps", "star"]].mean().round(2).T.to_string())
    print(r[r.season == 2026].sort_values("pay").team.tolist())
if __name__ == "__main__": main()

"""Per-game unit stats, quarterback lines and injury load for the second version."""
import os, re, sys, urllib.request, urllib.error
import numpy as np, pandas as pd
from build_features import DATA, FIRST, LAST
REL = "https://github.com/nflverse/nflverse-data/releases/download/"
REN = {"OAK": "LV", "SD": "LAC", "STL": "LA", "LAR": "LA", "JAC": "JAX", "BLT": "BAL", "CLV": "CLE", "ARZ": "ARI", "HST": "HOU", "SL": "LA"}
refresh = "--refresh" in sys.argv
def get(kind, y):
    p = os.path.join(DATA, f"{kind}_{y}.csv")
    if not os.path.exists(p) or (refresh and y == LAST):
        try: urllib.request.urlretrieve(f"{REL}{kind}/{kind}_{y}.csv", p)
        except urllib.error.HTTPError: return None
    d = pd.read_csv(p, low_memory=False)
    return d if len(d) > 50 else None
norm = lambda s: re.sub(r"[^a-z]", "", re.sub(r"\b(jr|sr|ii|iii|iv|v)\b\.?", "", str(s).lower()))
grp = lambda p: "ol" if p in ("T", "G", "C", "OL", "OT", "OG") else "skill" if p in ("WR", "TE", "RB", "FB", "HB") else "db" if p in ("CB", "S", "SS", "FS", "DB") else "front" if p in ("DE", "DT", "NT", "LB", "ILB", "OLB", "MLB", "DL", "EDGE") else None
def main():
    C = ["game_id", "posteam", "epa", "qb_epa", "success", "pass", "rush", "down", "sack", "qb_dropback", "id", "interception", "fumble_lost", "special"]
    U, Q = [], []
    for y in range(FIRST, LAST + 1):
        if not os.path.exists(os.path.join(DATA, f"pbp_{y}.parquet")): continue
        p = pd.read_parquet(os.path.join(DATA, f"pbp_{y}.parquet"), columns=C)
        p = p[p.posteam.notna() & (p.posteam != "") & p.epa.notna()].copy()
        p["nt"] = (p.interception != 1) & (p.fumble_lost != 1)
        s = p[(p["pass"] == 1) | (p["rush"] == 1)]
        k = ["game_id", "posteam"]
        u = pd.concat({"pass": s[(s["pass"] == 1) & s.nt].groupby(k).epa.mean(), "rush": s[(s["rush"] == 1) & s.nt].groupby(k).epa.mean(),
            "sack": s[s.qb_dropback == 1].groupby(k).sack.mean(), "early": s[s.down.isin([1, 2])].groupby(k).success.mean(),
            "st": p[p.special == 1].groupby(k).epa.sum()}, axis=1)
        U.append(u.reset_index())
        q = s[(s.qb_dropback == 1) & s.id.notna()].groupby(k + ["id"]).qb_epa.agg(["sum", "size"]).reset_index(); Q.append(q)
    pd.concat(U).to_csv(os.path.join(DATA, "units.csv"), index=False); pd.concat(Q).to_csv(os.path.join(DATA, "qbs.csv"), index=False)
    out = []
    for y in range(2012, LAST + 1):
        inj, sn = get("injuries", y), get("snap_counts", y)
        if inj is None or sn is None: print("no injury load", y); continue
        for d in (inj, sn): d["team"] = d.team.replace(REN)
        sn["n"] = sn.player.map(norm); sn["pct"] = sn[["offense_pct", "defense_pct"]].max(axis=1)
        sn["g"] = sn.position.map(grp)
        inj = inj[inj.report_status.isin(["Out", "Doubtful"])].copy(); inj["n"] = inj.full_name.map(norm)
        wk = {t: sorted(g.week.unique()) for t, g in sn.groupby("team")}
        piv = {t: g.pivot_table(index="n", columns="week", values="pct", aggfunc="max").fillna(0) for t, g in sn.groupby("team")}
        pos = sn.dropna(subset=["g"]).drop_duplicates(["team", "n"]).set_index(["team", "n"]).g.to_dict()
        for (t, w), g in inj.groupby(["team", "week"]):
            prev = [x for x in wk.get(t, []) if x < w][-4:]
            if not prev: continue
            r = dict(season=y, week=w, team=t, ol=0., skill=0., db=0., front=0.)
            share = piv[t][prev].mean(axis=1)
            for n in set(g.n):
                if n in share.index and (t, n) in pos: r[pos[t, n]] += share[n]
            out.append(r)
    i = pd.DataFrame(out); i.to_csv(os.path.join(DATA, "injload.csv"), index=False)
    print(i.groupby("season")[["ol", "skill", "db", "front"]].mean().round(2)); print(pd.concat(U).describe().round(3).loc[["count", "mean", "std"]])

if __name__ == "__main__":
    main()

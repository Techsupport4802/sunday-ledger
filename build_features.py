"""Download nflverse play-by-play and reduce it to one row of stats per game."""
import os, sys, datetime, urllib.request, urllib.error
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
PBP = "https://github.com/nflverse/nflverse-data/releases/download/pbp/play_by_play_{}.parquet"
GAMES = "https://raw.githubusercontent.com/nflverse/nfldata/master/data/games.csv"
_t = datetime.date.today(); FIRST, LAST = 2006, _t.year if _t.month >= 8 else _t.year - 1   # an NFL season runs Sept to Feb
COLS = ["game_id", "posteam_type", "play_type", "epa", "success", "wp",
        "interception", "fumble_lost", "pass", "rush", "qtr"]

def fetch(url, path, refresh=False):
    if refresh or not os.path.exists(path):
        urllib.request.urlretrieve(url, path)

def season_stats(y, refresh):
    path = os.path.join(DATA, f"pbp_{y}.parquet")
    try: fetch(PBP.format(y), path, refresh)
    except urllib.error.HTTPError:                 # the new season's file doesn't exist until it starts
        if os.path.exists(path): pass
        else: print("no play-by-play yet for", y); return None
    p = pd.read_parquet(path, columns=COLS)
    p = p[((p["pass"] == 1) | (p["rush"] == 1)) & p.epa.notna() & p.posteam_type.notna()].copy()
    p["to"] = ((p.interception == 1) | (p.fumble_lost == 1)).astype(int)
    p["epa_nt"] = p.epa.where(p.to == 0)          # EPA with turnover plays removed
    out = []
    for tag, q in (("all", p), ("ng", p[(p.wp.between(.05, .95)) | (p.qtr <= 2)])):
        g = q.groupby(["game_id", "posteam_type"]).agg(
            epa=("epa", "mean"), epa_nt=("epa_nt", "mean"), sr=("success", "mean"),
            to=("to", "sum"), n=("epa", "size")).unstack()
        out.append(pd.DataFrame({f"{c}_{tag}": g[c]["home"] - g[c]["away"] for c in ("epa", "epa_nt", "sr", "to", "n")}))
    return pd.concat(out, axis=1)

if __name__ == "__main__":
    os.makedirs(DATA, exist_ok=True)
    refresh = "--refresh" in sys.argv              # re-download the current season
    fetch(GAMES, os.path.join(DATA, "games.csv"), refresh)
    f = pd.concat([x for x in (season_stats(y, refresh and y == LAST) for y in range(FIRST, LAST + 1)) if x is not None])
    g = pd.read_csv(os.path.join(DATA, "games.csv"), low_memory=False)
    g = g[g.season.between(FIRST, LAST)]
    ren = {"OAK": "LV", "SD": "LAC", "STL": "LA"}
    g[["home_team", "away_team"]] = g[["home_team", "away_team"]].replace(ren)
    keep = ["game_id", "season", "game_type", "week", "gameday", "gametime", "away_team", "away_score", "home_team",
            "home_score", "location", "result", "spread_line", "home_moneyline", "away_moneyline"]
    d = g[keep].merge(f, left_on="game_id", right_index=True, how="left").sort_values(["gameday", "gametime", "game_id"])
    d.to_csv(os.path.join(DATA, "features.csv"), index=False)
    pl = d[d.result.notna()]
    print(len(d), "games,", len(pl), "played,", pl.epa_all.isna().sum(), "played without stats; latest", pl.gameday.max())
    print(pl[pl.epa_all.isna()].game_id.tolist()[:20]); print("no spread:", pl.spread_line.isna().sum())
    print(pl[["result","epa_all","epa_nt_all","sr_all","epa_nt_ng","sr_ng","to_all"]].corr().result.round(3).to_dict())

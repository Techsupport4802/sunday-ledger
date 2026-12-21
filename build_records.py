"""The record book: site/data/records.json, built from the site's own data files (every season since 2006).

    python build_records.py

Standard library only, so it runs on every Netlify deploy and in the weekly update. Regular-season
and playoff games both count unless a list says otherwise.
"""
import json, os, glob, math

D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "site", "data")
load = lambda n: json.load(open(os.path.join(D, n)))
meta = load("meta.json"); CUR = meta["current"]
TOP = 12

def vegas_p(spread):   # home win chance implied by the closing spread (13.5 points ~ one standard deviation)
    return 0.5 * (1 + math.erf(spread / 13.5 / math.sqrt(2)))

def main():
    G = load("games.json"); c = {k: i for i, k in enumerate(G["cols"])}
    first_po = {}
    for r in G["games"]:
        if r[c["game_type"]] == 1: first_po[r[c["season"]]] = min(first_po.get(r[c["season"]], 99), r[c["week"]])
    RN = ["Wild Card", "Divisional", "Conference", "Super Bowl"]
    rnd = lambda y, w, po: RN[w - first_po[y]] if po and y in first_po and 0 <= w - first_po[y] < 4 else ("Playoffs" if po else f"Week {w}")
    games, seasons, streaks, peaks = [], [], [], []
    for f in sorted(glob.glob(os.path.join(D, "season_*.json"))):
        S = json.load(open(f)); y = S["season"]
        for tm in S["teams"]:
            for g in tm["games"]:
                games.append(dict(y=y, w=g[0], po=g[1], when=rnd(y, g[0], g[1]), t=tm["t"], opp=g[2][3:], where=g[2][:2], res=g[3], g=g[4]))
            played = len(tm["games"])
            if played >= 8 and y < CUR or played >= 8 and y == CUR:
                seasons.append(dict(y=y, t=tm["t"], g=tm["grade"], rec=f"{tm['w']}-{tm['l']}" + (f"-{tm['ti']}" if tm["ti"] else ""), done=y < CUR))
    for f in sorted(glob.glob(os.path.join(D, "weeks_*.json"))):
        W = json.load(open(f)); y = W["season"]; run = None
        for wk in W["weeks"]:
            top = min(wk["teams"].items(), key=lambda kv: kv[1][1])[0]
            if run and run["t"] == top: run["n"] += 1; run["to"] = wk["label"]
            else:
                if run: streaks.append(run)
                run = dict(y=y, t=top, n=1, frm=wk["label"], to=wk["label"])
            t, v = max(wk["teams"].items(), key=lambda kv: kv[1][0]); peaks.append(dict(y=y, t=t, r=v[0], after=wk["label"]))
        if run: run["live"] = y == CUR; streaks.append(run)

    # upsets, by the model's pregame chance and by Vegas
    called, missed = [], []
    last_wk = {}
    for r in G["games"]:
        if r[c["game_type"]] == 0: last_wk[r[c["season"]]] = max(last_wk.get(r[c["season"]], 0), r[c["week"]])
    for r, e in zip(G["games"], G["E"]):
        hs, as_ = r[c["home_score"]], r[c["away_score"]]
        if hs is None or hs == as_: continue
        hw = hs > as_; win, lose = (r[c["home_team"]], r[c["away_team"]]) if hw else (r[c["away_team"]], r[c["home_team"]])
        pm = e if hw else 1 - e; sp = r[c["spread_line"]]
        base = dict(y=r[c["season"]], w=r[c["week"]], po=r[c["game_type"]], when=rnd(r[c["season"]], r[c["week"]], r[c["game_type"]]), win=win, lose=lose, score=f"{max(hs, as_)}-{min(hs, as_)}", model=round(pm, 3))
        if sp is not None:
            pv = vegas_p(sp); pv = pv if hw else 1 - pv
            final_week = r[c["game_type"]] == 0 and r[c["week"]] == last_wk[r[c["season"]]]   # Vegas knows who's resting starters; the model doesn't
            if pm > 0.5 and pv < 0.5 and not final_week: called.append(dict(base, vegas=round(pv, 3), gap=round(pm - pv, 3)))
        missed.append(base)

    pick = lambda xs, key, rev=True, n=TOP: sorted(xs, key=key, reverse=rev)[:n]
    peak_best = {}
    for p in peaks:                                   # one entry per team-season: its highest rating
        k = (p["y"], p["t"])
        if k not in peak_best or p["r"] > peak_best[k]["r"]: peak_best[k] = p
    out = dict(
        updated=meta["updated"], current=CUR,
        best_games=pick(games, lambda x: x["g"]),
        worst_games=pick(games, lambda x: x["g"], rev=False),
        best_seasons=pick([s for s in seasons], lambda x: x["g"]),
        worst_seasons=pick([s for s in seasons], lambda x: x["g"], rev=False),
        peaks=pick(list(peak_best.values()), lambda x: x["r"]),
        streaks=pick(streaks, lambda x: (x["n"], -x["y"])),
        called=pick(called, lambda x: x["gap"]),
        missed=pick(missed, lambda x: x["model"], rev=False),
    )
    json.dump(out, open(os.path.join(D, "records.json"), "w"), separators=(",", ":"))
    # every playoff game, small enough for the Playoffs page to load instantly: {season: [[week, home, away, home score, away score, model home chance]]}
    po = {}
    for row, e in zip(G["games"], G["E"]):
        if row[c["game_type"]] == 1:
            po.setdefault(str(row[c["season"]]), []).append([row[c["week"]], row[c["home_team"]], row[c["away_team"]], row[c["home_score"]], row[c["away_score"]], round(e, 3)])
    json.dump(po, open(os.path.join(D, "postseason.json"), "w"), separators=(",", ":"))
    print("records: " + ", ".join(f"{k} {len(v)}" for k, v in out.items() if isinstance(v, list)))

if __name__ == "__main__":
    main()

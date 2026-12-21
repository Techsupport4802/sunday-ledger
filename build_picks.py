"""Checks and publishes the reader's weekly picks (site/picks/dante.csv) as site/data/dante.json.

dante.csv columns: game_id,pick,made_at,note
    game_id  like 2026_16_HOU_PHI (season_week_AWAY_HOME)
    pick     the team code picked to win
    made_at  when the pick was made, UTC, like 2026-12-24T18:02:11Z
    note     optional, a line of reasoning

The build stops (and the live site keeps its last good version) if a pick names a team that isn't
in that game, a game is picked twice, or a pick was made at or after kickoff. Kickoff times come from
site/data/kickoffs.json, written by export_site.py. Every edit to dante.csv is public in the repo's history.
Standard library only, so Netlify can run it on every deploy.
"""
import csv, json, os, sys
from datetime import datetime

ROOT = os.path.dirname(os.path.abspath(__file__))
SRC, KO, OUT = (os.path.join(ROOT, "site", *p) for p in (("picks", "dante.csv"), ("data", "kickoffs.json"), ("data", "dante.json")))
ts = lambda s: datetime.fromisoformat(s.strip().replace("Z", "+00:00"))

def main():
    kick = json.load(open(KO)) if os.path.exists(KO) else {}
    rows, bad, seen = [], [], set()
    if os.path.exists(SRC):
        for n, r in enumerate(csv.DictReader(open(SRC, encoding="utf-8")), start=2):
            g, p = (r.get("game_id") or "").strip(), (r.get("pick") or "").strip().upper()
            if not g: continue
            parts = g.split("_")
            if len(parts) != 4: bad.append(f"line {n}: '{g}' isn't a game id"); continue
            if p not in parts[2:]: bad.append(f"line {n}: {p} isn't playing in {g}"); continue
            if g in seen: bad.append(f"line {n}: {g} is picked twice"); continue
            seen.add(g)
            try: made = ts(r["made_at"])
            except Exception: bad.append(f"line {n}: made_at '{r.get('made_at')}' isn't a UTC time like 2026-12-24T18:02:11Z"); continue
            if g not in kick: bad.append(f"line {n}: no kickoff time for {g}"); continue
            if made >= ts(kick[g]): bad.append(f"line {n}: {g} was picked at {r['made_at']}, after kickoff ({kick[g]})"); continue
            rows.append(dict(id=g, pick=p, made=made.strftime("%Y-%m-%dT%H:%M:%SZ"), note=(r.get("note") or "").strip()))
    json.dump(rows, open(OUT, "w"), indent=1, ensure_ascii=False)
    print(f"{len(rows)} pick(s) checked")
    for b in bad: print("REJECTED", b)
    if bad: sys.exit(1)

if __name__ == "__main__":
    main()

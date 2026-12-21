"""Weekly brief: the facts behind this week's column, pulled from the site's own data.

    python brief.py              # latest week
    python brief.py 2026 15      # a given season and week

Writes out/brief_<season>_w<week>.md and prints it. Every number comes from site/data,
so anything quoted from here matches what the site shows.
"""
import json, sys, os
PLAYOFFS = "--playoffs" in sys.argv
sys.argv = [a for a in sys.argv if a != "--playoffs"]

D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "site", "data")
load = lambda n: json.load(open(os.path.join(D, n + ".json")))
meta = load("meta")
season = int(sys.argv[1]) if len(sys.argv) > 1 else meta["current"]
W, S, G = load(f"weeks_{season}"), load(f"season_{season}"), load("games")
weeks = W["weeks"]
if len(sys.argv) > 2:
    wi = next(i for i, w in enumerate(weeks) if w["w"] == int(sys.argv[2]))
else:
    wi = len(weeks) - 1
now, prev = weeks[wi], weeks[wi - 1] if wi else None
wk = now["w"]
NAMES = meta["names"]
nm = lambda t: NAMES.get(t, t)
rec = lambda v: f"{v[4]}-{v[5]}" + (f"-{v[6]}" if v[6] else "")
out = []
P = out.append

P(f"# Brief: {season} {now['label']}" + (" (games still to play)" if now.get("partial") else ""))
P(f"Data updated {meta['updated']}. Power ratings: 1500 is average; 100 points is about 4 to 5 points on the scoreboard. Game grades run about -1 to 1; 0 is what an average team would do against that opponent.\n")

# rankings and movement
T = sorted(now["teams"].items(), key=lambda kv: kv[1][1])
def mv(t):
    return (prev["teams"][t][1] - now["teams"][t][1]) if prev and t in prev["teams"] else 0
P("## Top 10 power ratings")
for t, v in T[:10]:
    d = mv(t)
    P(f"{v[1]}. {nm(t)} {v[0]} ({rec(v)})" + (f", {'up' if d > 0 else 'down'} {abs(d)}" if d else ""))
if prev:
    top_prev = min(prev["teams"].items(), key=lambda kv: kv[1][1])[0]
    if top_prev != T[0][0]:
        P(f"\nNew No. 1: {nm(T[0][0])} took it from {nm(top_prev)}.")
    else:
        streak = 0
        for w in reversed(weeks[: wi + 1]):
            if min(w["teams"].items(), key=lambda kv: kv[1][1])[0] == T[0][0]: streak += 1
            else: break
        P(f"\n{nm(T[0][0])} have been No. 1 for {streak} straight week{'s' if streak > 1 else ''}.")
    moves = sorted(((mv(t), t) for t in now["teams"]), reverse=True)
    P("\n## Biggest moves")
    P("Up: " + "; ".join(f"{nm(t)} +{d} to {now['teams'][t][1]} (rating {now['teams'][t][0] - prev['teams'][t][0]:+d})" for d, t in moves[:4] if d > 0))
    P("Down: " + "; ".join(f"{nm(t)} -{-d} to {now['teams'][t][1]} (rating {now['teams'][t][0] - prev['teams'][t][0]:+d})" for d, t in moves[::-1][:4] if d < 0))

# this week's games, graded
games = []
for tm in S["teams"]:
    for g in tm["games"]:
        if g[0] == wk and not g[1]:
            games.append((g[4], tm["t"], g[2], g[3]))
if games:
    games.sort(reverse=True)
    line = lambda x: f"{nm(x[1])} {x[2]} {x[3]}: {x[0]:+.2f}"
    P("\n## Best performances (game grade)")
    for x in games[:5]: P("- " + line(x))
    P("\n## Worst performances")
    for x in games[::-1][:5]: P("- " + line(x))
    ugly = sorted([x for x in games if x[3].startswith("W") and x[0] < 0])
    if ugly:
        P("\n## Ugly wins (won, graded below average)")
        for x in ugly[:4]: P("- " + line(x))
    good_l = sorted([x for x in games if x[3].startswith("L") and x[0] > 0], reverse=True)
    if good_l:
        P("\n## Good losses (lost, graded above average)")
        for x in good_l[:4]: P("- " + line(x))

# upsets by the model's own pregame odds, and how the model and Vegas did
cols = G["cols"]; ix = {c: i for i, c in enumerate(cols)}
rows = [(i, g) for i, g in enumerate(G["games"]) if g[ix["season"]] == season and g[ix["week"]] == wk and g[ix["home_score"]] is not None]
if rows:
    right = vr = n = vn = 0; ups = []
    for i, g in rows:
        hs, as_ = g[ix["home_score"]], g[ix["away_score"]]
        if hs == as_: continue
        p = G["E"][i]; hw = hs > as_; n += 1; right += (p > 0.5) == hw
        sl = g[ix["spread_line"]]
        if sl: vn += 1; vr += (sl > 0) == hw
        pw = p if hw else 1 - p
        win, lose = (g[ix["home_team"]], g[ix["away_team"]]) if hw else (g[ix["away_team"]], g[ix["home_team"]])
        if pw < 0.4: ups.append((pw, win, lose, f"{max(hs, as_)}-{min(hs, as_)}"))
    P(f"\n## How the picks did")
    P(f"Model: {right} of {n} right." + (f" Vegas favorites: {vr} of {vn}." if vn else ""))
    if ups:
        P("Upsets by the model's numbers (winner had under 40%):")
        for pw, a, b, sc in sorted(ups): P(f"- {nm(a)} over {nm(b)} {sc}; model gave them {pw:.0%}")

# playoff odds
if now.get("odds"):
    o = now["odds"]; po = None
    for w in reversed(weeks[:wi]):
        if w.get("odds"): po = w["odds"]; break
    P("\n## Playoff odds")
    if po:
        sw = sorted(((o[t][0] - po[t][0], t) for t in o), key=lambda x: -abs(x[0]))
        for d, t in sw[:6]:
            if abs(d) >= 0.05: P(f"- {nm(t)}: {po[t][0]:.0%} to {o[t][0]:.0%}")
        cl = [t for t in o if o[t][0] >= 0.995 and po[t][0] < 0.995]; out_ = [t for t in o if o[t][0] <= 0.005 and po[t][0] > 0.005]
        if cl: P("Now locks (99.5%+): " + ", ".join(nm(t) for t in cl))
        if out_: P("Now out (under 0.5%): " + ", ".join(nm(t) for t in out_))
    bub = sorted([t for t in o if 0.2 <= o[t][0] <= 0.8], key=lambda t: -o[t][0])
    if bub: P("On the bubble (20 to 80%): " + ", ".join(f"{nm(t)} {o[t][0]:.0%}" for t in bub))
    sb = sorted(o, key=lambda t: -o[t][4])[:5]
    P("Super Bowl favorites: " + ", ".join(f"{nm(t)} {o[t][4]:.0%}" for t in sb))

# next week, where the model and Vegas disagree
if season == meta["current"] and meta.get("picks"):
    gaps = sorted(meta["picks"], key=lambda p: -abs(p["gap"]))
    P("\n## Next week: biggest model vs. Vegas gaps")
    for p in gaps[:4]:
        P(f"- {p['game']}: model {p['model']}% on the {p['pick']}, Vegas {p['market']}% ({p['line']})")

# every team, in power order: the facts for its note
P("\n## Every team (for the team notes)")
mine = {}
for tm in S["teams"]:
    for g in tm["games"]:
        if g[0] == wk and not g[1]: mine[tm["t"]] = g
odds_now = now.get("odds") or {}
po_ = None
for w in reversed(weeks[:wi]):
    if w.get("odds"): po_ = w["odds"]; break
for t, v in T:
    d = mv(t); bits = [f"{v[1]}. {nm(t)} ({t}), {rec(v)}, rating {v[0]}" + (f" ({'up' if d > 0 else 'down'} {abs(d)})" if d else "")]
    g = mine.get(t)
    bits.append(f"this week {g[2]} {g[3]}, grade {g[4]:+.2f}" if g else "no game yet this week")
    if t in odds_now:
        o = odds_now[t][0]; bits.append(f"playoffs {o:.0%}" + (f" (was {po_[t][0]:.0%})" if po_ and abs(o - po_[t][0]) >= 0.03 else ""))
    P("- " + "; ".join(bits))
P("\nTeam codes for the notes: " + " ".join(sorted(now["teams"])))

# playoff preview: every projected playoff team by seed, with the facts for a preview column
if PLAYOFFS:
    snap = next((w for w in reversed(weeks[: wi + 1]) if w.get("seeds")), None)
    info = {tm["t"]: tm for tm in S["teams"]}
    DIVS = {"AFC": "BUF MIA NE NYJ BAL CIN CLE PIT HOU IND JAX TEN DEN KC LV LAC", "NFC": "DAL NYG PHI WAS CHI DET GB MIN ATL CAR NO TB ARI LA SF SEA"}
    if not snap:
        P("\n## Playoff preview\nNo seed projections for this season yet.")
    else:
        P(f"\n## Playoff preview (projected seeds after {snap['label']})")
        P("Most likely seeding from 10,000 simulations. Rounds: make it / reach the divisional round / reach the conference game / win the conference / win it all.")
        for conf, ts in DIVS.items():
            ts = ts.split(); cells = sorted(((snap["seeds"][t][k], t, k) for t in ts for k in range(len(snap["seeds"][t]))), reverse=True)
            seed, usedT, usedS = {}, set(), set()
            for p, t, k in cells:
                if t in usedT or k in usedS: continue
                seed[k] = (t, p); usedT.add(t); usedS.add(k)
            P(f"\n### {conf}")
            for k in sorted(seed):
                t, p = seed[k]; v = snap["teams"][t]; r = snap["rounds"][t]; T = info[t]
                P(f"- {k + 1}. {nm(t)} ({t}), {rec(v)}: power {v[0]} ({v[1]}), season grade {v[2]:+.2f} ({v[3]}); {p:.0%} to land this seed")
                P(f"  rounds {r[0]:.0%} / {r[1]:.0%} / {r[2]:.0%} / {r[3]:.0%} / {r[4]:.0%}; last 4 margin {T['last4']:+.1f}; one-score games {T['ow']}-{T['ol']}; vs winning teams {T['qw']}-{T['qg'] - T['qw']}; QB {T['qb']}")
                P(f"  best game {T['best']}; worst game {T['worst']}")
        P("\nTemplate: site/columns/_playoffs_template.md")

# record book: anything from this week, or this season, that made a list
try:
    R = load("records"); hits = []
    for k, label in (("best_games", "best games ever"), ("worst_games", "worst games ever")):
        for i, x in enumerate(R[k]):
            if x["y"] == season and x["w"] == wk: hits.append(f"{nm(x['t'])} {x['where']} {x['opp']} {x['res']} is No. {i + 1} on the {label} list ({x['g']:+.2f})")
    for k, label in (("best_seasons", "best seasons"), ("worst_seasons", "worst seasons"), ("peaks", "highest ratings"), ("streaks", "longest runs at No. 1")):
        for i, x in enumerate(R[k]):
            if x["y"] == season: hits.append(f"{nm(x['t'])} are No. {i + 1} on the {label} list since 2006")
    for k, label in (("called", "upsets the model saw coming"), ("missed", "upsets the model missed")):
        for i, x in enumerate(R[k]):
            if x["y"] == season and x["w"] == wk: hits.append(f"{nm(x['win'])} over {nm(x['lose'])} is No. {i + 1} on {label}")
    if hits:
        P("\n## Record book")
        for h in hits: P("- " + h)
except FileNotFoundError:
    pass

text = "\n".join(out) + "\n"
os.makedirs("out", exist_ok=True)
fn = os.path.join("out", f"brief_{season}_w{wk}.md"); open(fn, "w").write(text)
print(text)

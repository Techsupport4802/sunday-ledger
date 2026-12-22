"""Pick the week's best games to preview and print a fact sheet for each.

    python3 tools/preview_picker.py          # next week, top 3
    python3 tools/preview_picker.py 16 5     # week 16, top 5

A game scores higher when the result moves playoff chances a lot, when both teams are good,
and when it's close. The fact sheet holds the numbers a preview usually needs.
"""
import json, sys
from collections import defaultdict

D = "site/data/"
W = json.load(open(D + "weeks_2026.json"))["weeks"]
now = W[-1]
iw = next(w for w in reversed(W) if w.get("ifwin"))["ifwin"]
K = json.load(open(D + "kickoffs.json"))
M = json.load(open(D + "meta.json"))
S = {t["t"]: t for t in json.load(open(D + "season_2026.json"))["teams"]}
G = json.load(open(D + "breakdowns_2026.json"))["games"]
hfa = M["params"]["hfa"]
week = int(sys.argv[1]) if len(sys.argv) > 1 else now["w"] + 1
top = int(sys.argv[2]) if len(sys.argv) > 2 else 3

# per-team play-by-play averages, offense and defense, with league ranks
st = defaultdict(lambda: {"o": [], "d": []})
for k, g in G.items():
    _, _, a, h = k.split("_")
    st[h]["o"].append(g["home"]["off"]); st[a]["d"].append(g["home"]["off"])
    st[a]["o"].append(g["away"]["off"]); st[h]["d"].append(g["away"]["off"])
avg = lambda L, f: sum(x[f] * x["n"] for x in L) / sum(x["n"] for x in L)
def rank(t, f, side):
    order = sorted(st, key=lambda x: avg(st[x][side], f), reverse=(side == "o"))
    return order.index(t) + 1
ordn = lambda n: f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"

games = []
for k, at in K.items():
    y, w, a, h = k.split("_")
    if y != "2026" or int(w) != week: continue
    ra, rh = now["teams"][a][0], now["teams"][h][0]
    p = 1 / (1 + 10 ** (-(rh - ra + hfa) / 400))
    swing = sum(abs(iw[t][0] - iw[t][1]) for t in (a, h) if t in iw)
    score = swing * 2 + (ra + rh - 3000) / 200 + (1 - abs(p - 0.5) * 2) * 0.5
    games.append((score, k, at, a, h, p))

for score, k, at, a, h, p in sorted(games, reverse=True)[:top]:
    line = next((g["line"] for g in M["live"] if g["id"] == k), None)
    print(f"\n=== {a} at {h}  ({at} UTC)  pick score {score:.2f}")
    print(f"  model: {h} {p:.0%}, {a} {1 - p:.0%}" + (f" | Vegas line {line:+}" if line is not None else " | no Vegas line yet"))
    for t in (a, h):
        s, o = S[t], now["odds"][t]
        print(f"  {t} {s['w']}-{s['l']}{'-' + str(s['ti']) if s['ti'] else ''} | power {s['power']} ({ordn(s['prank'])}), "
              f"season grade {s['grade']:+.2f} ({ordn(s['grank'])}) | QB {s['qb']}")
        print(f"     points {s['pf']}-{s['pa']} a game, last 4 margin {s['last4']:+} | one-score games {s['ow']}-{s['ol']}")
        print(f"     offense: success rate {ordn(rank(t, 'sr', 'o'))}, EPA {ordn(rank(t, 'epa', 'o'))}, "
              f"{sum(x['to'] for x in st[t]['o'])} giveaways | defense: success rate {ordn(rank(t, 'sr', 'd'))}, "
              f"EPA {ordn(rank(t, 'epa', 'd'))}, {sum(x['to'] for x in st[t]['d'])} takeaways")
        print(f"     odds: playoffs {o[0]:.1%}, division {o[1]:.1%}, bye {o[2]:.1%}, Super Bowl {o[4]:.1%}")
        if t in iw: print(f"     playoff chance if they win {iw[t][0]:.1%}, if they lose {iw[t][1]:.1%}")
        print(f"     last 5: " + "; ".join(f"{g[2]} {g[3]} ({g[4]:+.2f})" for g in s["games"][-5:]))
    for gk, g in G.items():
        if set(gk.split("_")[2:]) == {a, h}:
            print(f"  earlier: {gk}  {g['as_']}-{g['hs']} (away-home), grades {g['away']['grade']:+.2f} / {g['home']['grade']:+.2f}")
    later = [x for x in K if x.startswith("2026") and int(x.split("_")[1]) > week and set(x.split("_")[2:]) == {a, h}]
    if later: print("  they meet again:", later)

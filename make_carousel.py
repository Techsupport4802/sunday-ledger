"""The weekly Instagram carousel: six 1080x1350 slides from the latest data.

    python make_carousel.py

Writes site/share/carousel/<season>-w<week>-1.png ... -6.png. Needs Pillow.

Layout rules, so every slide lines up:
  - one margin (M) on both sides; every row's number column right-aligns to the same edge
  - every slide: small green kicker, then one headline line in the same size
  - rows are a fixed height; team colors appear as a straight bar or a full block, never a sliver
  - the only slants are the logo's speed stripe and the link-in-bio bar
"""
import json, os
from PIL import Image, ImageDraw, ImageFilter
from make_rankings_image import SITE, font, teams, contrast, tile_color

D = os.path.join(SITE, "data")
load = lambda n: json.load(open(os.path.join(D, n + ".json")))
T = teams()
W_, H_, M = 1080, 1350, 72
R = W_ - M                                   # right edge every number aligns to
BG, INK, MUT, DIM, GRN, RED, WHITE = "#0e1116", "#f3f5f7", "#8f99a5", "#262d36", "#3fd08f", "#ff6b5e", "#ffffff"
X = lambda s: font("ArchivoBlackCondItalic.ttf", s)
C = lambda s: font("ArchivoBlackCond.ttf", s)
A = lambda s, wght=700, wdth=100: font("Archivo.ttf", s, wght, wdth)
NAME = lambda t: T[t][1].upper()
ordinal = lambda n: f"{n}{'th' if 11 <= n % 100 <= 13 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"
HEAD_Y, KICK = 150, A(26, 800, 90)
TOP = 330                                    # where content starts under the headline

def bright(t):
    for c in (T[t][2], T[t][3]):
        if contrast(c, BG) >= 3: return c
    r, g, b = (int(T[t][2][i:i + 2], 16) for i in (1, 3, 5))
    for _ in range(30):
        r, g, b = (v + (255 - v) * 0.08 for v in (r, g, b)); h = "#%02x%02x%02x" % (int(r), int(g), int(b))
        if contrast(h, BG) >= 3: return h
    return INK

def block_colors(t):
    """Main team color for a big block, unless it's nearly the background (then the second color leads)."""
    c1, c2 = tile_color(T[t][2]), T[t][3]
    if contrast(c1, BG) < 1.6: c1, c2 = tile_color(c2), T[t][2]
    return c1, c2

def on(c): return WHITE if contrast(c, WHITE) >= contrast(c, BG) else BG

def slide(page, total, week, kicker, title):
    im = Image.new("RGB", (W_, H_), BG); d = ImageDraw.Draw(im)
    d.polygon([(0, 0), (330, 0), (312, 12), (0, 12)], fill=GRN)
    d.text((M, 58), "SUNDAY LEDGER", font=X(30), fill=INK)
    d.text((R, 62), f"{page:02d}/{total:02d}", font=C(26), fill=MUT, anchor="ra")
    d.text((M, HEAD_Y), kicker.upper(), font=KICK, fill=GRN)
    size = 118
    while title and d.textlength(title, font=X(size)) > R - M + 6: size -= 2      # headlines always fit inside the margins
    d.text((M - 6, HEAD_Y + 30 + (118 - size) // 2), title, font=X(size), fill=INK)
    d.line([M, 1236, R, 1236], fill=DIM, width=2)
    d.text((M, 1258), "SUNDAYLEDGER.ORG", font=C(28), fill=INK)
    d.text((R, 1258), f"WEEK {week}", font=C(28), fill=GRN, anchor="ra")
    return im, d

def bar(d, t, x, y, h): d.rectangle([x, y, x + 8, y + h], fill=bright(t))

def finish(im):
    n = Image.effect_noise((W_ // 2, H_ // 2), 30).resize((W_, H_)).filter(ImageFilter.GaussianBlur(0.8))
    return Image.blend(im, Image.merge("RGB", (n, n, n)), 6 / 255)

def main():
    meta = load("meta"); y = meta["current"]; W = load(f"weeks_{y}")["weeks"]; S = load(f"season_{y}")
    now, prev = W[-1], W[-2]; wk = now["w"]; total = 6; slides = []
    out = os.path.join(SITE, "share", "carousel"); os.makedirs(out, exist_ok=True)
    rec = lambda v: f"{v[4]}-{v[5]}" + (f"-{v[6]}" if v[6] else "")

    # 1 - top 10
    im, d = slide(1, total, wk, f"Week {wk}", "POWER RANKINGS")
    top = sorted(now["teams"].items(), key=lambda kv: kv[1][1])[:10]
    yy = TOP
    t, v = top[0]; c1, c2 = block_colors(t); fg = on(c1)                 # No. 1: a full block
    d.rectangle([M, yy, R, yy + 128], fill=c1); d.rectangle([M, yy + 120, R, yy + 128], fill=c2)
    d.text((M + 28, yy + 62), "1", font=X(96), fill=fg, anchor="lm")
    d.text((M + 110, yy + 44), NAME(t), font=X(70), fill=fg, anchor="lm")
    d.text((M + 112, yy + 92), rec(v), font=A(22), fill=fg, anchor="lm")
    d.text((R - 28, yy + 62), str(v[0]), font=C(56), fill=fg, anchor="rm")
    yy += 128 + 22
    for t, v in top[1:]:
        mv = prev["teams"][t][1] - v[1]
        d.text((M + 54, yy + 38), str(v[1]), font=X(52), fill=MUT, anchor="rm")
        bar(d, t, M + 78, yy + 10, 58)
        d.text((M + 106, yy + 26), NAME(t), font=X(48), fill=INK, anchor="lm")
        d.text((M + 108, yy + 62), rec(v), font=A(20), fill=MUT, anchor="lm")
        d.text((R - 96, yy + 38), str(v[0]), font=C(42), fill=INK, anchor="rm")
        d.text((R, yy + 38), (("+" if mv > 0 else "\u2212") + str(abs(mv))) if mv else "\u2013", font=C(38), fill=GRN if mv > 0 else RED if mv < 0 else MUT, anchor="rm")
        yy += 82
    slides.append(im)

    # 2 - movers
    im, d = slide(2, total, wk, f"Week {wk}", "WHO MOVED")
    mv = sorted(((prev["teams"][t][1] - v[1], v[0] - prev["teams"][t][0], t) for t, v in now["teams"].items()), reverse=True)
    yy = TOP
    for label, rows, col in (("Rising", [m for m in mv if m[0] > 0][:3], GRN), ("Falling", [m for m in mv if m[0] < 0][::-1][:3], RED)):
        d.text((M, yy), label.upper(), font=KICK, fill=col); yy += 52
        for dr, dp, t in rows:
            bar(d, t, M, yy + 8, 84)
            d.text((M + 30, yy + 28), NAME(t), font=X(64), fill=INK, anchor="lm")
            d.text((M + 32, yy + 78), f"NOW {ordinal(now['teams'][t][1]).upper()}   RATING {dp:+d}", font=A(22, 700, 90), fill=MUT, anchor="lm")
            d.text((R, yy + 50), ("+" if dr > 0 else "\u2212") + str(abs(dr)), font=X(96), fill=col, anchor="rm")
            yy += 116
        yy += 40
    slides.append(im)

    # 3 - the week in three games: full blocks in the team's colors, score as the hero
    games = [(g[4], tm["t"], g) for tm in S["teams"] for g in tm["games"] if g[0] == wk and not g[1]]
    best = max(games, key=lambda x: x[0]); wins = [x for x in games if x[2][3][0] == "W"]; ugly = min(wins, key=lambda x: x[0]) if wins else None
    live = [g for g in meta["live"] if g["season"] == y and g["week"] == wk and g["S"] is not None and g["S"] != 0.5]
    ups = sorted((((g["p"] if g["S"] == 1 else 1 - g["p"]), g) for g in live), key=lambda x: x[0])
    scored = lambda t, g: (t, g[2][3:], *map(int, g[3].split(" ")[1].split("-")))
    blocks = [("Game of the week", *scored(best[1], best[2]), f"Grade {best[0]:+.2f}, the best of the week")]
    if ups and ups[0][0] < 0.45:
        p, g = ups[0]; wn = g["home"] if g["S"] == 1 else g["away"]; ls = g["away"] if wn == g["home"] else g["home"]; a, b = sorted(map(int, g["score"].split("-")), reverse=True)
        blocks.append(("Biggest upset", wn, ls, a, b, f"The model gave them {round(p * 100)}%"))
    if ugly and ugly[0] < 0.1: blocks.append(("Ugliest win", *scored(ugly[1], ugly[2]), f"Grade {ugly[0]:+.2f}. A win is a win"))
    else:
        worst = min(games, key=lambda x: x[0]); blocks.append(("Rough day", *scored(worst[1], worst[2]), f"Grade {worst[0]:+.2f}, the worst of the week"))
    im, d = slide(3, total, wk, f"Week {wk}", ["", "ONE GAME", "TWO GAMES", "THREE GAMES"][len(blocks)])
    yy = TOP
    for label, t, o, a, b, sub in blocks:
        c1, c2 = block_colors(t); fg = on(c1)
        d.rectangle([M, yy, R, yy + 262], fill=c1); d.rectangle([M, yy + 254, R, yy + 262], fill=c2)
        d.text((M + 32, yy + 28), label.upper(), font=A(24, 800, 90), fill=fg)
        d.text((M + 26, yy + 60), f"{a}\u2013{b}", font=X(128), fill=fg)
        d.text((R - 32, yy + 82), NAME(t), font=X(52), fill=fg, anchor="ra")
        d.text((R - 32, yy + 142), ("OVER " if a > b else "LOST TO ") + NAME(o), font=A(22, 800, 90), fill=fg, anchor="ra")
        d.text((M + 32, yy + 214), sub.upper(), font=A(22, 700, 90), fill=fg)
        yy += 262 + 28
    slides.append(im)

    # 4 - model vs Vegas
    im, d = slide(4, total, wk, f"Week {wk} picks", "MODEL VS. VEGAS")
    m_r = sum((g["p"] >= 0.5) == (g["S"] == 1) for _, g in ups); vg = [g for _, g in ups if g.get("line")]; v_r = sum((g["line"] > 0) == (g["S"] == 1) for g in vg)
    yy = TOP
    for x0, label, rec_, col in ((M, "The model", f"{m_r}-{len(ups) - m_r}", GRN), (W_ // 2 + 20, "Vegas favorites", f"{v_r}-{len(vg) - v_r}", INK)):
        d.text((x0, yy), label.upper(), font=KICK, fill=MUT)
        d.text((x0 - 8, yy + 30), rec_, font=X(210), fill=col)
    yy += 330
    d.line([M, yy, R, yy], fill=DIM, width=2); yy += 44
    bt = meta["backtest"]; n = sum(r["games"] for r in bt); Mo = sum(r["model"] * r["games"] for r in bt) / n; V = sum(r["vegas"] * r["games"] for r in bt) / n
    d.text((M, yy), f"Every game since {bt[0]['season']}".upper(), font=KICK, fill=GRN); yy += 70
    rows = (("Coin flip", 0.5, MUT), ("Home team, every time", 0.535, MUT), ("The model", Mo, GRN), ("Vegas", V, INK))
    x0, x1 = M + 360, R - 130
    for label, val, col in rows:
        d.text((M, yy + 18), label.upper(), font=A(24, 800, 90), fill=col, anchor="lm")
        d.rectangle([x0, yy + 14, x1, yy + 22], fill=DIM)
        cx = x0 + (val - 0.5) / 0.2 * (x1 - x0); d.rectangle([x0, yy + 14, cx, yy + 22], fill=col)
        d.ellipse([cx - 13, yy + 5, cx + 13, yy + 31], fill=col)
        d.text((R, yy + 18), f"{val * 100:.1f}%", font=C(38), fill=col, anchor="rm")
        yy += 74
    slides.append(im)

    # 5 - playoff stakes
    snap = next((w for w in reversed(W) if w.get("ifwin")), None)
    im, d = slide(5, total, wk, "Playoff race", "WIN AND YOU'RE IN")
    yy = TOP
    d.text((M, yy), "PLAYOFF CHANCES NEXT WEEK", font=KICK, fill=MUT)
    d.text((R - 190, yy), "WIN", font=KICK, fill=GRN, anchor="ra"); d.text((R, yy), "LOSE", font=KICK, fill=RED, anchor="ra")
    yy += 64
    if snap:
        iw = snap["ifwin"]; st = sorted([t for t in iw if iw[t][0] - iw[t][1] >= 0.05], key=lambda t: iw[t][1] - iw[t][0])[:6]
        for t in st:
            w_, l_, o, home = iw[t]
            bar(d, t, M, yy + 8, 84)
            d.text((M + 30, yy + 28), NAME(t), font=X(60), fill=INK, anchor="lm")
            d.text((M + 32, yy + 76), f"{'VS' if home else 'AT'} {NAME(o)}", font=A(22, 700, 90), fill=MUT, anchor="lm")
            d.text((R - 190, yy + 50), f"{round(w_ * 100)}%", font=X(76), fill=GRN, anchor="rm")
            d.text((R, yy + 50), f"{round(l_ * 100)}%", font=X(76), fill=RED, anchor="rm")
            if t != st[-1]: d.line([M + 30, yy + 116, R, yy + 116], fill=DIM, width=2)
            yy += 130
    slides.append(im)

    # 6 - the site
    im, d = slide(6, total, wk, "Every week", "")
    yy = HEAD_Y + 30
    for ln in ("THE WHOLE", "LEAGUE,", "GRADED."):
        d.text((M - 8, yy), ln, font=X(170), fill=INK); yy += 150
    yy += 50
    for line in ("Rankings for all 32 teams", "Playoff odds, seed by seed", "A note on every team, every week", "Picks logged before kickoff"):
        d.rectangle([M, yy + 14, M + 16, yy + 30], fill=GRN)
        d.text((M + 36, yy + 22), line.upper(), font=C(38), fill=INK, anchor="lm"); yy += 66
    d.polygon([(M, 1060), (R + 20, 1060), (R, 1180), (M - 20, 1180)], fill=GRN)
    d.text((W_ // 2, 1120), "LINK IN BIO", font=X(80), fill=BG, anchor="mm")
    slides.append(im)

    for i, s in enumerate(slides, 1): finish(s).save(os.path.join(out, f"{y}-w{wk}-{i}.png"))
    print("made", len(slides), "slides for week", wk)

if __name__ == "__main__":
    main()

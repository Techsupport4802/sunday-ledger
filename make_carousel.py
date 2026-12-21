"""The weekly Instagram carousel: six 1080x1350 slides from the latest data.

    python make_carousel.py

Writes site/share/carousel/<season>-w<week>-1.png ... -6.png. Style: a dark sports-graphics look with
huge condensed italic type, team colors as solid blocks, and one big number per slide. Needs Pillow.
"""
import json, os, random
from PIL import Image, ImageDraw, ImageFilter
from make_rankings_image import SITE, font, teams, contrast, tile_color

D = os.path.join(SITE, "data")
load = lambda n: json.load(open(os.path.join(D, n + ".json")))
T = teams()
W_, H_ = 1080, 1350
BG, INK, MUT, DIM, GRN, RED, WHITE = "#0e1116", "#f3f5f7", "#9aa4b0", "#2a313b", "#3fd08f", "#ff6b5e", "#ffffff"
X = lambda s: font("ArchivoBlackCondItalic.ttf", s)                        # display: heavy condensed italic
C = lambda s: font("ArchivoBlackCond.ttf", s)                              # heavy condensed upright
A = lambda s, wght=600, wdth=100: font("Archivo.ttf", s, wght, wdth)       # text
ordinal = lambda n: f"{n}{'th' if 11 <= n % 100 <= 13 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"
NAME = lambda t: T[t][1].upper()

def grain(im, amount=10):
    random.seed(7); n = Image.effect_noise((W_ // 2, H_ // 2), 40).resize((W_, H_)).filter(ImageFilter.GaussianBlur(0.6))
    return Image.blend(im, Image.merge("RGB", (n, n, n)), amount / 255)

def bright(t):
    """A team color that stands out on the dark background (main color if it can, else the second, else lightened)."""
    for c in (T[t][2], T[t][3]):
        if contrast(c, BG) >= 3: return c
    r, g, b = (int(T[t][2][i:i + 2], 16) for i in (1, 3, 5))
    for _ in range(30):
        r, g, b = (v + (255 - v) * 0.08 for v in (r, g, b)); h = "#%02x%02x%02x" % (int(r), int(g), int(b))
        if contrast(h, BG) >= 3: return h
    return INK

def on(c): return WHITE if contrast(c, WHITE) >= contrast(c, BG) else BG

def frame(page, total, week):
    im = Image.new("RGB", (W_, H_), BG); d = ImageDraw.Draw(im)
    d.polygon([(0, 0), (300, 0), (270, 14), (0, 14)], fill=GRN)          # the speed stripe from the logo
    d.text((64, 54), "SUNDAY LEDGER", font=X(34), fill=INK)
    d.text((1016, 58), f"WEEK {week}", font=C(30), fill=GRN, anchor="ra")
    d.line([64, 1258, 1016, 1258], fill=DIM, width=2)
    d.text((64, 1282), "SUNDAYLEDGER.ORG", font=C(30), fill=INK)
    d.text((1016, 1282), f"{page:02d} / {total:02d}", font=C(30), fill=MUT, anchor="ra")
    return im, d

def slab(d, x, y, w, h, t, skew=14):
    """A slanted block in the team's main color with its second color as an edge."""
    c1, c2 = tile_color(T[t][2]), T[t][3]
    if w < 60: c1 = c2 = bright(t)                                     # thin bars: the color that shows up on the dark background
    elif contrast(c1, BG) < 1.6: c1, c2 = tile_color(c2), T[t][2]       # near-black teams (Saints, Raiders, Steelers): lead with the second color
    d.polygon([(x + skew, y), (x + w + skew, y), (x + w, y + h), (x, y + h)], fill=c2)
    d.polygon([(x + skew - 4, y), (x + w + skew - 10, y), (x + w - 10, y + h), (x - 4, y + h)], fill=c1)
    return c1

def headline(d, lines, y, size=150, color=INK):
    for ln in lines:
        d.text((58, y), ln, font=X(size), fill=color); y += int(size * 0.86)
    return y

def main():
    meta = load("meta"); y = meta["current"]; W = load(f"weeks_{y}")["weeks"]; S = load(f"season_{y}")
    now, prev = W[-1], W[-2]; wk = now["w"]; total = 6; slides = []
    out = os.path.join(SITE, "share", "carousel"); os.makedirs(out, exist_ok=True)

    # 1 - cover + top 10
    im, d = frame(1, total, wk)
    yy = headline(d, ["POWER", "RANKINGS"], 110, 156)
    top = sorted(now["teams"].items(), key=lambda kv: kv[1][1])[:10]
    yy += 44
    for i, (t, v) in enumerate(top):
        mv = prev["teams"][t][1] - v[1]
        if i == 0:   # No. 1 gets the full team-color band
            c1 = slab(d, 40, yy, 1000, 112, t, 20); fg = on(c1)
            d.text((84, yy + 56), "1", font=X(104), fill=fg, anchor="lm")
            d.text((176, yy + 56), NAME(t), font=X(80), fill=fg, anchor="lm")
            d.text((1000, yy + 40), str(v[0]), font=C(46), fill=fg, anchor="rm")
            d.text((1000, yy + 82), f"{v[4]}-{v[5]}", font=A(24, 700), fill=fg, anchor="rm")
            yy += 130; continue
        d.text((96, yy + 34), str(v[1]), font=X(56), fill=MUT, anchor="mm")
        d.rectangle([150, yy + 8, 158, yy + 60], fill=bright(t))
        d.text((176, yy + 34), NAME(t), font=X(52), fill=INK, anchor="lm")
        d.text((176 + d.textlength(NAME(t), font=X(52)) + 16, yy + 40), f"{v[4]}-{v[5]}" + (f"-{v[6]}" if v[6] else ""), font=A(22, 600), fill=MUT, anchor="lm")
        d.text((880, yy + 34), str(v[0]), font=C(40), fill=INK, anchor="rm")
        if mv: d.text((1000, yy + 34), ("+" if mv > 0 else "\u2212") + str(abs(mv)), font=C(36), fill=GRN if mv > 0 else RED, anchor="rm")
        yy += 70
    slides.append(im)

    # 2 - movers
    im, d = frame(2, total, wk)
    mv = sorted(((prev["teams"][t][1] - v[1], v[0] - prev["teams"][t][0], t) for t, v in now["teams"].items()), reverse=True)
    yy = 120
    for label, rows, col in (("RISING", [m for m in mv if m[0] > 0][:3], GRN), ("FALLING", [m for m in mv if m[0] < 0][::-1][:3], RED)):
        d.text((58, yy), label, font=X(120), fill=col); yy += 140
        for dr, dp, t in rows:
            slab(d, 64, yy + 6, 22, 76, t, 8)
            d.text((112, yy), NAME(t), font=X(64), fill=INK)
            d.text((114, yy + 70), f"NOW {ordinal(now['teams'][t][1]).upper()}  \u00b7  RATING {dp:+d}", font=A(22, 700, 90), fill=MUT)
            d.text((1016, yy + 44), ("+" if dr > 0 else "\u2212") + str(abs(dr)), font=X(96), fill=col, anchor="rm")
            yy += 118
        yy += 30
    slides.append(im)

    # 3 - the games that told the story: one band per game in the team's colors, score huge
    im, d = frame(3, total, wk)
    games = [(g[4], tm["t"], g) for tm in S["teams"] for g in tm["games"] if g[0] == wk and not g[1]]
    best = max(games, key=lambda x: x[0]); wins = [x for x in games if x[2][3][0] == "W"]; ugly = min(wins, key=lambda x: x[0]) if wins else None
    live = [g for g in meta["live"] if g["season"] == y and g["week"] == wk and g["S"] is not None and g["S"] != 0.5]
    ups = sorted((((g["p"] if g["S"] == 1 else 1 - g["p"]), g) for g in live), key=lambda x: x[0])
    def scored(t, g):   # (team, opponent, team's points, opponent's points)
        o, (r, sc) = g[2][3:], g[3].split(" "); a, b = map(int, sc.split("-")); return t, o, a, b
    blocks = [("GAME OF THE WEEK", *scored(best[1], best[2]), f"GRADE {best[0]:+.2f}  \u00b7  BEST OF THE WEEK")]
    if ups and ups[0][0] < 0.45:
        p, g = ups[0]; wn = g["home"] if g["S"] == 1 else g["away"]; ls = g["away"] if wn == g["home"] else g["home"]; a, b = sorted(map(int, g["score"].split("-")), reverse=True)
        blocks.append(("BIGGEST UPSET", wn, ls, a, b, f"THE MODEL GAVE THEM {round(p * 100)}%"))
    if ugly and ugly[0] < 0.1: blocks.append(("UGLIEST WIN", *scored(ugly[1], ugly[2]), f"GRADE {ugly[0]:+.2f}  \u00b7  A WIN IS A WIN"))
    else:
        worst = min(games, key=lambda x: x[0]); blocks.append(("ROUGH DAY", *scored(worst[1], worst[2]), f"GRADE {worst[0]:+.2f}  \u00b7  WORST OF THE WEEK"))
    yy = headline(d, ["THE WEEK IN", f"{['', 'ONE GAME', 'TWO GAMES', 'THREE GAMES'][len(blocks)]}"], 110, 118) + 30
    for label, t, o, a, b, sub in blocks:
        c1 = slab(d, 40, yy, 1000, 270, t, 30); fg = on(c1)
        d.text((80, yy + 26), label, font=A(26, 800, 90), fill=fg)
        d.text((80, yy + 70), f"{a}\u2013{b}", font=X(130), fill=fg)
        d.text((1000, yy + 96), NAME(t), font=X(48), fill=fg, anchor="ra")
        d.text((1000, yy + 150), ("OVER " if a > b else "LOST TO ") + NAME(o), font=A(24, 800, 90), fill=fg, anchor="ra")
        d.text((80, yy + 222), sub, font=A(24, 700, 90), fill=fg)
        yy += 300
    slides.append(im)

    # 4 - model vs Vegas
    im, d = frame(4, total, wk)
    yy = headline(d, ["MODEL", "VS. VEGAS"], 110, 150) + 56
    m_r = sum((g["p"] >= 0.5) == (g["S"] == 1) for _, g in ups); vg = [g for _, g in ups if g.get("line")]; v_r = sum((g["line"] > 0) == (g["S"] == 1) for g in vg)
    for x0, label, rec, col in ((64, "THE MODEL", f"{m_r}-{len(ups) - m_r}", GRN), (560, "VEGAS", f"{v_r}-{len(vg) - v_r}", INK)):
        d.text((x0, yy), label, font=A(28, 800, 90), fill=MUT); d.text((x0 - 6, yy + 34), rec, font=X(190), fill=col)
    d.text((64, yy + 250), f"WEEK {wk}", font=A(24, 800, 90), fill=MUT)
    yy += 330; d.line([64, yy, 1016, yy], fill=DIM, width=2); yy += 40
    bt = meta["backtest"]; n = sum(r["games"] for r in bt); M = sum(r["model"] * r["games"] for r in bt) / n; V = sum(r["vegas"] * r["games"] for r in bt) / n
    d.text((64, yy), f"EVERY GAME SINCE {bt[0]['season']}", font=A(26, 800, 90), fill=GRN); yy += 60
    x0, x1 = 90, 990
    d.line([x0, yy + 110, x1, yy + 110], fill=DIM, width=4)
    for v, lab, col in ((0.5, "COIN FLIP", MUT), (M, "MODEL", GRN), (V, "VEGAS", INK)):
        cx = x0 + (v - 0.5) / 0.2 * (x1 - x0); d.line([cx, yy + 80, cx, yy + 140], fill=col, width=6)
        top_ = lab != "MODEL"
        d.text((cx, yy + 14 if top_ else yy + 156), f"{v * 100:.1f}%", font=C(40), fill=col, anchor="ma")
        d.text((cx, yy + 56 if top_ else yy + 200), lab, font=A(20, 800, 90), fill=col, anchor="ma")
    slides.append(im)

    # 5 - playoff stakes
    snap = next((w for w in reversed(W) if w.get("ifwin")), None)
    im, d = frame(5, total, wk)
    yy = headline(d, ["WIN AND", "YOU'RE IN"], 110, 150) + 36
    d.text((64, yy), "PLAYOFF CHANCES WITH A WIN, OR A LOSS, NEXT WEEK", font=A(24, 800, 90), fill=MUT); yy += 60
    d.text((760, yy), "WIN", font=A(22, 800, 90), fill=GRN, anchor="ma"); d.text((946, yy), "LOSE", font=A(22, 800, 90), fill=RED, anchor="ma"); yy += 40
    if snap:
        iw = snap["ifwin"]; st = sorted([t for t in iw if iw[t][0] - iw[t][1] >= 0.05], key=lambda t: iw[t][1] - iw[t][0])[:5]
        for t in st:
            w_, l_, o, home = iw[t]
            slab(d, 64, yy + 4, 22, 92, t, 8)
            d.text((112, yy), NAME(t), font=X(58), fill=INK)
            d.text((114, yy + 66), f"{'VS' if home else 'AT'} {NAME(o)}", font=A(22, 800, 90), fill=MUT)
            d.text((800, yy + 46), f"{round(w_ * 100)}", font=X(84), fill=GRN, anchor="rm"); d.text((804, yy + 22), "%", font=C(30), fill=GRN)
            d.text((986, yy + 46), f"{round(l_ * 100)}", font=X(84), fill=RED, anchor="rm"); d.text((990, yy + 22), "%", font=C(30), fill=RED)
            yy += 122
    slides.append(im)

    # 6 - the site
    im, d = frame(6, total, wk)
    yy = headline(d, ["THE WHOLE", "LEAGUE,", "GRADED."], 110, 150) + 40
    for line in ("RANKINGS FOR ALL 32 TEAMS", "PLAYOFF ODDS, SEED BY SEED", "A COLUMN ON EVERY TEAM, EVERY WEEK", "PICKS LOGGED BEFORE KICKOFF"):
        d.polygon([(64, yy + 8), (92, yy + 8), (84, yy + 30), (56, yy + 30)], fill=GRN)
        d.text((112, yy), line, font=C(40), fill=INK); yy += 70
    d.polygon([(40, 1060), (1040, 1060), (1016, 1200), (16, 1200)], fill=GRN)
    d.text((W_ // 2, 1130), "LINK IN BIO", font=X(84), fill=BG, anchor="mm")
    slides.append(im)

    for i, s in enumerate(slides, 1): grain(s).save(os.path.join(out, f"{y}-w{wk}-{i}.png"))
    print("made", len(slides), "slides for week", wk)

if __name__ == "__main__":
    main()

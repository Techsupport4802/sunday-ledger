"""The weekly Instagram carousel: six 1080x1350 slides from the latest data, in the site's style.

    python make_carousel.py

Writes site/share/carousel/<season>-w<week>-1.png ... -6.png. Slide 1 is the top 10 (make_rankings_image.py).
Needs Pillow.
"""
import json, os
from PIL import Image, ImageDraw
from make_rankings_image import SITE, INK, MUT, LINE, GRN, RED, BG, font, teams, contrast, tile_color, main as top10

D = os.path.join(SITE, "data")
load = lambda n: json.load(open(os.path.join(D, n + ".json")))
T = teams()
W_, H_ = 1080, 1350

def canvas(kicker, title, page, total):
    im = Image.new("RGB", (W_, H_), BG); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W_, 16], fill=GRN)
    logo = os.path.join(SITE, "icon-192.png")
    if os.path.exists(logo):
        L = Image.open(logo).convert("RGBA").resize((56, 56)); m = Image.new("L", (56, 56), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, 55, 55], 13, fill=255); im.paste(L, (64, 56), m)
    d.text((134, 64), "SUNDAY LEDGER", font=font("ArchivoBlackCondItalic.ttf", 36), fill=INK)
    d.text((1016, 84), f"{page}/{total}", font=font("Archivo.ttf", 24, 700, 100), fill=MUT, anchor="rm")
    d.text((64, 160), kicker.upper(), font=font("Archivo.ttf", 28, 800, 90), fill=GRN)
    y = 196
    for line in title.split("\n"):
        d.text((64, y), line, font=font("ArchivoBlackCond.ttf", 76), fill=INK); y += 84
    d.rectangle([0, 1280, W_, H_], fill=GRN)
    d.text((W_ // 2, 1315), "sundayledger.org", font=font("Archivo.ttf", 32, 800, 100), fill="#ffffff", anchor="mm")
    return im, d, y + 24

def tile(im, d, t, x, y, s=60):
    c1 = tile_color(T[t][2]); c2 = T[t][3]; tx = "#ffffff" if contrast(c1, "#ffffff") >= contrast(c1, INK) else INK
    r = int(s * 0.24); d.rounded_rectangle([x, y, x + s, y + s], r, fill=c2); d.rounded_rectangle([x, y, x + s, y + int(s * 0.88)], r, fill=c1); d.rectangle([x, y + s // 2, x + s, y + int(s * 0.88)], fill=c1)
    d.text((x + s // 2, y + int(s * 0.44)), t, font=font("ArchivoBlackCond.ttf", int(s * 0.36)), fill=tx, anchor="mm")

def arrow(d, x, cy, up, col):
    d.polygon([(x, cy + 8), (x + 20, cy + 8), (x + 10, cy - 9)] if up else [(x, cy - 8), (x + 20, cy - 8), (x + 10, cy + 9)], fill=col)

ordinal = lambda n: f"{n}{'th' if 11 <= n % 100 <= 13 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"

def wrap(d, text, f, width):
    out, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if d.textlength(t, font=f) <= width: cur = t
        else: out.append(cur); cur = w
    return out + ([cur] if cur else [])

def main():
    meta = load("meta"); y = meta["current"]; W = load(f"weeks_{y}")["weeks"]; S = load(f"season_{y}")
    now, prev = W[-1], W[-2]; wk = now["w"]; nm = lambda t: T[t][1]
    out = os.path.join(SITE, "share", "carousel"); os.makedirs(out, exist_ok=True)
    slides = []
    top10(); slides.append(Image.open(os.path.join(SITE, "share", "rankings-latest.png")).convert("RGB"))
    total = 6

    # 2: movers
    im, d, top = canvas(f"Week {wk} power rankings", "Who moved", 2, total)
    mv = sorted(((prev["teams"][t][1] - v[1], v[0] - prev["teams"][t][0], t) for t, v in now["teams"].items()), reverse=True)
    groups = [("Climbing", [m for m in mv if m[0] > 0][:3], GRN), ("Sliding", [m for m in mv if m[0] < 0][::-1][:3], RED)]
    yy = top + 20
    for label, rows, col in groups:
        d.text((64, yy), label.upper(), font=font("Archivo.ttf", 26, 800, 90), fill=col); yy += 50
        for dr, dp, t in rows:
            tile(im, d, t, 64, yy, 72)
            d.text((158, yy + 2), nm(t), font=font("ArchivoBlackCond.ttf", 48), fill=INK)
            d.text((160, yy + 56), f"Now {ordinal(now['teams'][t][1])} \u00b7 rating {dp:+d}", font=font("Archivo.ttf", 26, 500, 100), fill=MUT)
            arrow(d, 920, yy + 36, dr > 0, col); d.text((1016, yy + 36), str(abs(dr)), font=font("Archivo.ttf", 44, 800, 100), fill=col, anchor="rm")
            yy += 108
        yy += 24
    slides.append(im)

    # 3: three games
    im, d, top = None, None, None
    games = [(g[4], tm["t"], g) for tm in S["teams"] for g in tm["games"] if g[0] == wk and not g[1]]
    best = max(games, key=lambda x: x[0]); ugly = min([x for x in games if x[2][3][0] == "W"], key=lambda x: x[0], default=None)
    live = [g for g in meta["live"] if g["season"] == y and g["week"] == wk and g["S"] is not None and g["S"] != 0.5]
    ups = sorted((((g["p"] if g["S"] == 1 else 1 - g["p"]), g) for g in live), key=lambda x: x[0])
    blocks = []
    def line_for(t, g):
        o, (r, sc) = g[2][3:], g[3].split(" "); a, b = sc.split("-")
        return f"{nm(t)} {a}, {nm(o)} {b}" if r == "W" else f"{nm(o)} {b}, {nm(t)} {a}"
    blocks.append(("Game of the week", best[1], line_for(best[1], best[2]), f"Game grade {best[0]:+.2f}, the best of the week"))
    if ups and ups[0][0] < 0.45:
        p, g = ups[0]; win = g["home"] if g["S"] == 1 else g["away"]; lose = g["away"] if win == g["home"] else g["home"]
        a, b = sorted(map(int, g["score"].split("-")), reverse=True)
        blocks.append(("Biggest upset", win, f"{nm(win)} {a}, {nm(lose)} {b}", f"The model gave the {nm(win)} {round(p * 100)}% before kickoff"))
    if ugly and ugly[0] < 0.1:
        blocks.append(("Ugliest win", ugly[1], line_for(ugly[1], ugly[2]), f"Game grade {ugly[0]:+.2f}. A win, but not a good one"))
    else:
        worst = min(games, key=lambda x: x[0])
        blocks.append(("Rough day", worst[1], line_for(worst[1], worst[2]), f"Game grade {worst[0]:+.2f}, the worst of the week"))
    im, d, top = canvas(f"Week {wk}", f"{['', 'One game', 'Two games', 'Three games'][len(blocks)]}\nthat told the story", 3, total)
    yy = top + 16
    for label, t, head, sub in blocks:
        d.rounded_rectangle([64, yy, 1016, yy + 250], 18, outline=LINE, width=3)
        d.text((96, yy + 30), label.upper(), font=font("Archivo.ttf", 24, 800, 90), fill=GRN)
        tile(im, d, t, 96, yy + 76, 80)
        hf = font("ArchivoBlackCond.ttf", 50)
        d.text((200, yy + 84), head, font=hf, fill=INK)
        for k, ln in enumerate(wrap(d, sub, font("Archivo.ttf", 28, 500, 100), 780)[:2]): d.text((200, yy + 150 + k * 36), ln, font=font("Archivo.ttf", 28, 500, 100), fill=MUT)
        yy += 280
    slides.append(im)

    # 4: how the picks did
    im, d, top = canvas(f"Week {wk} picks", "Model vs. Vegas", 4, total)
    m_r = sum((g["p"] >= 0.5) == (g["S"] == 1) for _, g in ups); v_g = [g for _, g in ups if g.get("line")]; v_r = sum((g["line"] > 0) == (g["S"] == 1) for g in v_g)
    bt = meta["backtest"]; n = sum(r["games"] for r in bt); M = sum(r["model"] * r["games"] for r in bt) / n; V = sum(r["vegas"] * r["games"] for r in bt) / n
    yy = top + 20
    for label, rec, col in (("The model", f"{m_r}-{len(ups) - m_r}", GRN), ("Vegas favorites", f"{v_r}-{len(v_g) - v_r}", INK)):
        d.text((64, yy), label, font=font("Archivo.ttf", 34, 700, 100), fill=MUT)
        d.text((1016, yy - 14), rec, font=font("ArchivoBlackCond.ttf", 96), fill=col, anchor="ra"); yy += 120
    d.line([64, yy, 1016, yy], fill=LINE, width=3); yy += 36
    d.text((64, yy), f"SINCE {bt[0]['season']}", font=font("Archivo.ttf", 26, 800, 90), fill=GRN); yy += 50
    for label, v, col in (("Coin flip", 0.5, MUT), ("The model", M, GRN), ("Vegas", V, INK)):
        d.text((64, yy), label, font=font("Archivo.ttf", 32, 600, 100), fill=INK if col != MUT else MUT)
        x0, x1 = 330, 880; d.rounded_rectangle([x0, yy + 12, x1, yy + 30], 9, fill="#eef0f2")
        cx = x0 + (v - 0.5) / 0.22 * (x1 - x0); d.ellipse([cx - 14, yy + 7, cx + 14, yy + 35], fill=col)
        d.text((1016, yy + 21), f"{v * 100:.1f}%", font=font("Archivo.ttf", 32, 700, 100), fill=INK, anchor="rm"); yy += 70
    note = "Every pick is logged before kickoff and never changed. The full record is on the site."
    for k, ln in enumerate(wrap(d, note, font("Archivo.ttf", 28, 500, 100), 950)): d.text((64, yy + 20 + k * 38), ln, font=font("Archivo.ttf", 28, 500, 100), fill=MUT)
    slides.append(im)

    # 5: playoff stakes
    snap = next((w for w in reversed(W) if w.get("ifwin")), None)
    im, d, top = canvas("Playoff race", "What's at stake\nnext week", 5, total)
    yy = top + 10
    if snap:
        iw = snap["ifwin"]; st = sorted([t for t in iw if iw[t][0] - iw[t][1] >= 0.05], key=lambda t: iw[t][1] - iw[t][0])[:5]
        d.text((790, yy), "WIN", font=font("Archivo.ttf", 22, 800, 90), fill=MUT, anchor="ma"); d.text((950, yy), "LOSE", font=font("Archivo.ttf", 22, 800, 90), fill=MUT, anchor="ma"); yy += 40
        for t in st:
            w_, l_, o, home = iw[t]
            tile(im, d, t, 64, yy, 64)
            d.text((150, yy - 2), nm(t), font=font("ArchivoBlackCond.ttf", 44), fill=INK)
            d.text((152, yy + 46), f"{'vs' if home else 'at'} {nm(o)}", font=font("Archivo.ttf", 26, 500, 100), fill=MUT)
            d.text((790, yy + 32), f"{round(w_ * 100)}%", font=font("Archivo.ttf", 42, 800, 100), fill=GRN, anchor="mm")
            d.text((950, yy + 32), f"{round(l_ * 100)}%", font=font("Archivo.ttf", 42, 800, 100), fill=RED, anchor="mm")
            yy += 112
        d.text((64, yy + 10), "Playoff chances from 10,000 simulations of the rest of the season.", font=font("Archivo.ttf", 26, 500, 100), fill=MUT)
    slides.append(im)

    # 6: call to action
    im, d, top = canvas("Every week", "The full picture\nis on the site", 6, total)
    yy = top + 30
    for head, sub in (("Rankings for all 32 teams", "Power ratings, season grades and every game graded"), ("Playoff odds", "Every team's chances, seed by seed, with a win or a loss"),
                      ("The column", "A take on the week, plus a note on every team"), ("Picks", "Logged before kickoff, with the record against Vegas")):
        d.ellipse([64, yy + 12, 84, yy + 32], fill=GRN)
        d.text((108, yy), head, font=font("ArchivoBlackCond.ttf", 46), fill=INK)
        d.text((110, yy + 56), sub, font=font("Archivo.ttf", 28, 500, 100), fill=MUT); yy += 128
    d.rounded_rectangle([64, yy + 20, 1016, yy + 130], 18, fill=INK)
    d.text((W_ // 2, yy + 75), "Link in bio", font=font("ArchivoBlackCond.ttf", 52), fill="#ffffff", anchor="mm")
    slides.append(im)

    for i, s in enumerate(slides, 1): s.save(os.path.join(out, f"{y}-w{wk}-{i}.png"))
    print("made", len(slides), "slides for week", wk)

if __name__ == "__main__":
    main()

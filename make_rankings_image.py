"""This week's top 10 as a 1080x1350 image (Instagram portrait; works on X too).

    python make_rankings_image.py

Writes site/share/rankings-<season>-w<week>.png and site/share/rankings-latest.png from the latest snapshot.
The weekly update runs it after the export. Needs Pillow.
"""
import json, os, re
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(ROOT, "site")
F = lambda n: os.path.join(ROOT, "assets", "fonts", n)
INK, MUT, LINE, GRN, RED, BG = "#0e1116", "#5f6773", "#e3e6ea", "#0d7f48", "#c5302a", "#ffffff"

def font(name, size, wght=None, wdth=None):
    f = ImageFont.truetype(F(name), size)
    if wght or wdth: f.set_variation_by_axes([wght or 600, wdth or 100])
    return f

def teams():
    """Team colors and names, read from the site's own common.js so the two never drift apart."""
    js = open(os.path.join(SITE, "common.js"), encoding="utf-8").read()
    return {m[0]: (m[1], m[2], m[3], m[4]) for m in re.findall(r'(\w+): \["([^"]+)", "([^"]+)", "(#[0-9A-Fa-f]{6})", "(#[0-9A-Fa-f]{6})"\]', js)}

def lum(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    c = [v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4 for v in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]

def contrast(a, b):
    x, y = lum(a), lum(b); return (max(x, y) + 0.05) / (min(x, y) + 0.05)

def tile_color(c):   # same rule as the site: darken until white letters reach 4.5:1 if neither white nor black does
    if max(contrast(c, "#ffffff"), contrast(c, INK)) >= 4.5: return c
    r, g, b = (int(c[i:i + 2], 16) for i in (1, 3, 5))
    for _ in range(40):
        r, g, b = (round(v * 0.97) for v in (r, g, b)); h = f"#{r:02x}{g:02x}{b:02x}"
        if contrast(h, "#ffffff") >= 4.5: return h
    return c

def main():
    meta = json.load(open(os.path.join(SITE, "data", "meta.json"))); y = meta["current"]
    W = json.load(open(os.path.join(SITE, "data", f"weeks_{y}.json")))["weeks"]
    now, prev = W[-1], W[-2] if len(W) > 1 else None
    T = teams()
    im = Image.new("RGB", (1080, 1350), BG); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 1080, 16], fill=GRN)
    logo = os.path.join(SITE, "icon-192.png")
    if os.path.exists(logo):
        L = Image.open(logo).convert("RGBA").resize((72, 72)); m = Image.new("L", (72, 72), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, 71, 71], 16, fill=255); im.paste(L, (64, 56), m)
    d.text((152, 68), "SUNDAY LEDGER", font=font("ArchivoBlackCondItalic.ttf", 46), fill=INK)
    d.text((64, 170), "NFL POWER RANKINGS", font=font("Archivo.ttf", 28, 800, 90), fill=GRN)
    label = now["label"] if now["label"].startswith("Week") else now["label"] + " round"
    d.text((64, 204), f"After {label}" + (" (so far)" if now.get("partial") else ""), font=font("ArchivoBlackCond.ttf", 76), fill=INK)
    top = sorted(now["teams"].items(), key=lambda kv: kv[1][1])[:10]
    y0, rh = 330, 88
    nf, rf, recf, numf, mvf, tf = font("ArchivoBlackCond.ttf", 44), font("ArchivoBlackCond.ttf", 40), font("Archivo.ttf", 24, 500, 100), font("Archivo.ttf", 38, 700, 100), font("Archivo.ttf", 26, 700, 100), font("ArchivoBlackCond.ttf", 22)
    for i, (t, v) in enumerate(top):
        yy = y0 + i * rh
        if i: d.line([64, yy, 1016, yy], fill=LINE, width=2)
        d.text((64, yy + 22), str(v[1]), font=rf, fill=MUT)
        city, name, c1, c2 = T[t]; c1 = tile_color(c1); tx = "#ffffff" if contrast(c1, "#ffffff") >= contrast(c1, INK) else INK
        d.rounded_rectangle([132, yy + 14, 192, yy + 74], 14, fill=c2); d.rounded_rectangle([132, yy + 14, 192, yy + 66], 14, fill=c1); d.rectangle([132, yy + 40, 192, yy + 66], fill=c1)
        d.text((162, yy + 41), t, font=tf, fill=tx, anchor="mm")
        d.text((214, yy + 14), name, font=nf, fill=INK)
        rec = f"{v[4]}-{v[5]}" + (f"-{v[6]}" if v[6] else "")
        d.text((216, yy + 60), rec, font=recf, fill=MUT)
        d.text((900, yy + 44), str(v[0]), font=numf, fill=INK, anchor="rm")
        mv = prev["teams"][t][1] - v[1] if prev and t in prev["teams"] else 0
        if mv:
            col = GRN if mv > 0 else RED; d.text((1016, yy + 44), str(abs(mv)), font=mvf, fill=col, anchor="rm")
            x1 = 1016 - d.textlength(str(abs(mv)), font=mvf) - 8; cy = yy + 44
            d.polygon([(x1 - 18, cy + 7), (x1, cy + 7), (x1 - 9, cy - 8)] if mv > 0 else [(x1 - 18, cy - 7), (x1, cy - 7), (x1 - 9, cy + 8)], fill=col)
        else: d.text((1016, yy + 44), "\u2013", font=mvf, fill=MUT, anchor="rm")
    d.text((900, y0 - 14), "RATING", font=font("Archivo.ttf", 18, 700, 100), fill=MUT, anchor="rs")
    d.text((1016, y0 - 14), "WK", font=font("Archivo.ttf", 18, 700, 100), fill=MUT, anchor="rs")
    d.text((64, 1236), "1500 is an average team. Full rankings and playoff odds:", font=font("Archivo.ttf", 24, 500, 100), fill=MUT)
    d.rectangle([0, 1280, 1080, 1350], fill=GRN)
    d.text((540, 1315), "sundayledger.org", font=font("Archivo.ttf", 32, 800, 100), fill="#ffffff", anchor="mm")
    out = os.path.join(SITE, "share"); os.makedirs(out, exist_ok=True)
    name = f"rankings-{y}-w{now['w']}.png"; im.save(os.path.join(out, name)); im.save(os.path.join(out, "rankings-latest.png"))
    print("made", name)

if __name__ == "__main__":
    main()

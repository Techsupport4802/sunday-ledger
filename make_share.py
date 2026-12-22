"""Link-preview images for columns: site/share/<slug>.png, 1200x630, in the site's style.

    python make_share.py          # makes any that are missing (after build_columns.py has run)
    python make_share.py --all    # remakes all of them

Needs Pillow. The GitHub workflow "Share images" runs this whenever a column is pushed and commits the result.
"""
import json, os, sys
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.abspath(__file__))
F = lambda n: os.path.join(ROOT, "assets", "fonts", n)
OUT = os.path.join(ROOT, "site", "share")
INK, MUT, GRN, BG = "#0e1116", "#5f6773", "#0d7f48", "#ffffff"

def font(name, size, wght=None, wdth=None):
    f = ImageFont.truetype(F(name), size)
    if wght or wdth:
        f.set_variation_by_axes([wght or 600, wdth or 100])
    return f

def wrap(d, text, f, width):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if d.textlength(t, font=f) <= width: cur = t
        else: lines.append(cur); cur = w
    if cur: lines.append(cur)
    return lines

def card(c, path):
    im = Image.new("RGB", (1200, 630), BG); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 1200, 14], fill=GRN); d.rectangle([0, 590, 1200, 630], fill=GRN)
    logo = os.path.join(ROOT, "site", "icon-192.png")
    if os.path.exists(logo):
        L = Image.open(logo).convert("RGBA").resize((64, 64)); mask = Image.new("L", (64, 64), 0); ImageDraw.Draw(mask).rounded_rectangle([0, 0, 63, 63], 14, fill=255)
        im.paste(L, (72, 54), mask)
    d.text((152, 66), "SUNDAY LEDGER", font=font("ArchivoBlackCondItalic.ttf", 40), fill=INK)
    d.text((72, 160), (f"THE COLUMN  \u00b7  WEEK {c['week']}" if c.get("type", "column") == "column" else c.get("label", "").upper()), font=font("Archivo.ttf", 26, 800, 90), fill=GRN)
    title = c["title"].replace("*", "")
    for size in (84, 76, 68, 60, 54):          # largest size that fits in three lines
        hf = font("ArchivoBlackCond.ttf", size); lines = wrap(d, title, hf, 1056)
        if len(lines) <= 3: break
    y = 200
    for ln in lines[:3]:
        d.text((72, y), ln, font=hf, fill=INK); y += int(size * 1.08)
    if c.get("dek"):
        df = font("Archivo.ttf", 30, 500, 100); dl = wrap(d, c["dek"].replace("*", ""), df, 1056)
        room = max(0, (582 - y - 16) // 40)
        if room:
            if len(dl) > room: dl = dl[:room]; dl[-1] = dl[-1].rstrip(".,;") + "..."
            y += 16
            for ln in dl: d.text((72, y), ln, font=df, fill=MUT); y += 40
    d.text((1128, 598), "sundayledger.org", font=font("Archivo.ttf", 24, 700, 100), fill="#ffffff", anchor="ra")
    im.save(path)

def main():
    cols = json.load(open(os.path.join(ROOT, "site", "data", "columns.json")))
    os.makedirs(OUT, exist_ok=True); made = 0
    for c in cols:
        p = os.path.join(OUT, c["slug"] + ".png")
        if "--all" in sys.argv or not os.path.exists(p): card(c, p); made += 1
    print(f"{made} share image(s) made")

if __name__ == "__main__":
    main()

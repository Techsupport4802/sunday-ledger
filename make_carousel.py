"""The weekly Instagram carousel: six 1080x1350 slides from the latest data.

    python make_carousel.py

Each slide is laid out as HTML (real typography: letter spacing, tabular numbers, gradients) and captured
with a headless browser at 2x, then scaled to 1080x1350 for crisp edges. Writes
site/share/carousel/<season>-w<week>-1.png ... -6.png. Needs Playwright with Chromium and Pillow.
"""
import json, os, asyncio, html
from PIL import Image
from playwright.async_api import async_playwright
from make_rankings_image import SITE, teams, contrast, tile_color

ROOT = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(SITE, "data")
load = lambda n: json.load(open(os.path.join(D, n + ".json")))
T = teams()
FONTS = "file://" + os.path.join(ROOT, "assets", "fonts")
LOGO = "file://" + os.path.join(SITE, "favicon.svg")
BG = "#0c0f13"
esc = html.escape
ordinal = lambda n: f"{n}{'th' if 11 <= n % 100 <= 13 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"

def chip_colors(t):
    c1 = tile_color(T[t][2]); c2 = T[t][3]
    tx = "#ffffff" if contrast(c1, "#ffffff") >= contrast(c1, "#0e1116") else "#0e1116"
    return c1, c2, tx

def glow(t):
    """The team color that shows up on the dark background: used for the soft glow behind a slide."""
    for c in (T[t][2], T[t][3]):
        if contrast(c, BG) >= 2.2: return c
    return "#3fd08f"

def chip(t, s=56):
    c1, c2, tx = chip_colors(t)
    return f'<span class="chip" style="--s:{s}px;--c1:{c1};--c2:{c2};--tx:{tx}">{t}</span>'

CSS = f"""
@font-face {{ font-family: A; src: url('{FONTS}/Archivo.ttf'); font-style: normal; font-weight: 100 900; font-stretch: 62% 125%; }}
@font-face {{ font-family: A; src: url('{FONTS}/Archivo-Italic.ttf'); font-style: italic; font-weight: 100 900; font-stretch: 62% 125%; }}
* {{ box-sizing: border-box; margin: 0; padding: 0; }}
html, body {{ width: 1080px; height: 1350px; }}
body {{ background: {BG}; color: #f2f4f7; font-family: A; font-variant-numeric: tabular-nums; -webkit-font-smoothing: antialiased; overflow: hidden; }}
.s {{ position: relative; width: 1080px; height: 1350px; padding: 76px 80px 0; display: flex; flex-direction: column; }}
.s::before {{ content: ""; position: absolute; inset: 0; background: radial-gradient(900px 700px at 100% 0%, color-mix(in srgb, var(--glow, #3fd08f) 16%, transparent), transparent 70%); pointer-events: none; }}
.s::after {{ content: ""; position: absolute; left: 0; top: 0; width: 360px; height: 10px; background: #3fd08f; clip-path: polygon(0 0, 100% 0, 96% 100%, 0 100%); }}
.top {{ position: relative; display: flex; align-items: center; justify-content: space-between; }}
.brand {{ display: flex; align-items: center; gap: 14px; font: italic 900 30px/1 A; font-stretch: 68%; letter-spacing: .02em; text-transform: uppercase; }}
.brand img {{ width: 40px; height: 40px; }}
.pg {{ font: 600 20px/1 A; letter-spacing: .14em; color: #7d8794; }}
.eyebrow {{ position: relative; margin-top: 74px; font: 700 22px/1 A; letter-spacing: .16em; text-transform: uppercase; color: #3fd08f; }}
h1 {{ position: relative; margin-top: 16px; font: italic 900 116px/.9 A; font-stretch: 64%; letter-spacing: -.005em; text-transform: uppercase; }}
.body {{ position: relative; flex: 1; margin-top: 52px; display: flex; flex-direction: column; }}
.foot {{ position: relative; height: 104px; display: flex; align-items: center; justify-content: space-between; border-top: 1px solid rgba(255,255,255,.1); font: 700 20px/1 A; letter-spacing: .16em; text-transform: uppercase; color: #7d8794; }}
.foot b {{ color: #f2f4f7; font-weight: 800; }}
.chip {{ flex: none; width: var(--s); height: var(--s); border-radius: calc(var(--s) * .22); background: var(--c1); box-shadow: inset 0 calc(var(--s) * -.1) 0 var(--c2); color: var(--tx); display: grid; place-items: center; font: 800 calc(var(--s) * .3)/1 A; font-stretch: 80%; letter-spacing: .02em; padding-bottom: calc(var(--s) * .08); }}
.lab {{ font: 700 19px/1 A; letter-spacing: .14em; text-transform: uppercase; color: #7d8794; }}
.up {{ color: #3fd08f; }} .dn {{ color: #ff6b5e; }} .mu {{ color: #7d8794; }}
.nm {{ font: italic 900 50px/1 A; font-stretch: 66%; text-transform: uppercase; letter-spacing: .005em; }}
.sub {{ font: 600 19px/1 A; letter-spacing: .1em; text-transform: uppercase; color: #7d8794; margin-top: 8px; }}
.num {{ font: 800 40px/1 A; font-stretch: 85%; }}
.lead {{ display: grid; grid-template-columns: 64px 76px 1fr auto; align-items: center; gap: 0 22px; padding: 26px 30px; border-radius: 18px; background: linear-gradient(100deg, var(--tc) 0%, color-mix(in srgb, var(--tc) 55%, {BG}) 100%); color: var(--tt); margin-bottom: 18px; }}
.lead .rk {{ font: italic 900 92px/.8 A; font-stretch: 62%; }} .lead .nm {{ font-size: 76px; }} .lead .sub {{ color: inherit; opacity: .8; }} .lead .num {{ font-size: 56px; }}
.row {{ display: grid; grid-template-columns: 64px 56px 1fr 120px 64px; align-items: center; gap: 0 22px; height: 76px; border-bottom: 1px solid rgba(255,255,255,.07); padding: 0 30px; }}
.row:last-child {{ border-bottom: 0; }}
.row .rk {{ font: italic 800 40px/1 A; font-stretch: 70%; color: #7d8794; text-align: right; }}
.row .nm {{ font-size: 44px; }} .row .rec {{ font: 600 19px/1 A; color: #7d8794; letter-spacing: .06em; margin-left: 12px; font-style: normal; }}
.row .num {{ font-size: 34px; text-align: right; }} .row .mv {{ font: 800 26px/1 A; text-align: right; }}
.grp + .grp {{ margin-top: 46px; }}
.mrow {{ display: grid; grid-template-columns: 64px 1fr auto; align-items: center; gap: 0 26px; height: 120px; border-bottom: 1px solid rgba(255,255,255,.07); }}
.mrow:last-child {{ border-bottom: 0; }}
.big {{ font: italic 900 104px/1 A; font-stretch: 64%; }}
.card {{ position: relative; border-radius: 22px; padding: 30px 36px; overflow: hidden; background: linear-gradient(110deg, var(--tc) 0%, color-mix(in srgb, var(--tc) 62%, {BG}) 100%); color: var(--tt); }}
.card + .card {{ margin-top: 22px; }}
.card .lab {{ color: inherit; opacity: .85; }}
.card .score {{ font: italic 900 138px/.82 A; font-stretch: 62%; margin-top: 18px; letter-spacing: -.01em; }}
.card .who {{ position: absolute; right: 36px; top: 74px; text-align: right; }}
.card .who .nm {{ font-size: 56px; }} .card .who .sub {{ color: inherit; opacity: .85; }}
.card .note {{ margin-top: 18px; font: 600 21px/1.3 A; opacity: .9; }}
.recs {{ display: grid; grid-template-columns: 1fr 1fr; }}
.recs .big {{ font-size: 220px; line-height: .86; margin-top: 18px; }}
.ladder {{ margin-top: 64px; padding-top: 44px; border-top: 1px solid rgba(255,255,255,.1); }}
.lrow {{ display: grid; grid-template-columns: 330px 1fr 130px; align-items: center; gap: 0 24px; height: 74px; }}
.track {{ position: relative; height: 10px; border-radius: 5px; background: rgba(255,255,255,.08); }}
.track i {{ position: absolute; left: 0; top: 0; bottom: 0; border-radius: 5px; }}
.track b {{ position: absolute; top: 50%; width: 26px; height: 26px; margin: -13px 0 0 -13px; border-radius: 50%; border: 4px solid {BG}; }}
.lrow .lab {{ font-size: 20px; }}
.take {{ margin-top: 30px; font: 600 26px/1.35 A; color: #c9ced6; }} .lrow .num {{ text-align: right; font-size: 38px; }}
.shead {{ display: grid; grid-template-columns: 64px 1fr 170px 170px; align-items: end; gap: 0 26px; padding-bottom: 14px; }}
.srow {{ display: grid; grid-template-columns: 64px 1fr 170px 170px; align-items: center; gap: 0 26px; height: 116px; border-top: 1px solid rgba(255,255,255,.07); }}
.srow .pct {{ font: italic 900 82px/1 A; font-stretch: 64%; text-align: right; }}
.statement {{ font: italic 900 168px/.86 A; font-stretch: 62%; text-transform: uppercase; margin-top: 70px; position: relative; }}
.list {{ position: relative; margin-top: 54px; }}
.list div {{ display: flex; align-items: center; gap: 20px; height: 64px; font: 800 30px/1 A; font-stretch: 85%; letter-spacing: .04em; text-transform: uppercase; }}
.list div::before {{ content: ""; width: 14px; height: 14px; background: #3fd08f; border-radius: 3px; }}
.cta {{ position: relative; margin: auto 0 40px; height: 120px; display: grid; place-items: center; background: #3fd08f; color: {BG}; font: italic 900 72px/1 A; font-stretch: 64%; text-transform: uppercase; clip-path: polygon(2% 0, 100% 0, 98% 100%, 0 100%); }}
"""

def page(n, total, week, eyebrow, title, body, glow_c="#3fd08f", head=True):
    top = f'<div class="top"><div class="brand"><img src="{LOGO}">Sunday Ledger</div><div class="pg">{n:02d} / {total:02d}</div></div>'
    hd = f'<div class="eyebrow">{esc(eyebrow)}</div><h1>{esc(title)}</h1>' if head else ""
    foot = f'<div class="foot"><b>sundayledger.org</b><span>Week {week}</span></div>'
    return f'<!doctype html><html><head><meta charset="utf-8"><style>{CSS}</style></head><body><div class="s" style="--glow:{glow_c}">{top}{hd}<div class="body">{body}</div>{foot}</div></body></html>'

def team_bg(t):
    c1 = tile_color(T[t][2]); c2 = T[t][3]
    if contrast(c1, BG) < 1.6: c1 = tile_color(c2)
    tt = "#ffffff" if contrast(c1, "#ffffff") >= contrast(c1, "#0e1116") else "#0e1116"
    return c1, tt

def build():
    meta = load("meta"); y = meta["current"]; W = load(f"weeks_{y}")["weeks"]; S = load(f"season_{y}")
    now, prev = W[-1], W[-2]; wk = now["w"]; total = 6; pages = []
    rec = lambda v: f"{v[4]}-{v[5]}" + (f"-{v[6]}" if v[6] else "")
    NM = lambda t: esc(T[t][1])

    # 1 - power rankings
    top = sorted(now["teams"].items(), key=lambda kv: kv[1][1])[:10]
    t1, v1 = top[0]; tc, tt = team_bg(t1)
    rows = f'<div class="lead" style="--tc:{tc};--tt:{tt}"><div class="rk">1</div>{chip(t1, 76)}<div><div class="nm">{NM(t1)}</div><div class="sub">{rec(v1)}</div></div><div class="num">{v1[0]}</div></div>'
    for t, v in top[1:]:
        mv = prev["teams"][t][1] - v[1]
        mvs = f'<span class="{"up" if mv > 0 else "dn"}">{"+" if mv > 0 else "&minus;"}{abs(mv)}</span>' if mv else '<span class="mu">&ndash;</span>'
        rows += f'<div class="row"><div class="rk">{v[1]}</div>{chip(t, 52)}<div class="nm">{NM(t)}<span class="rec">{rec(v)}</span></div><div class="num">{v[0]}</div><div class="mv">{mvs}</div></div>'
    p1 = min(prev["teams"].items(), key=lambda kv: kv[1][1])[0]
    title1 = f"{T[t1][1]} stay on top" if p1 == t1 else f"{T[t1][1]} take over"
    pages.append(page(1, total, wk, f"Power rankings · Week {wk}", title1, rows, glow(t1)))

    # 2 - movers
    mv = sorted(((prev["teams"][t][1] - v[1], v[0] - prev["teams"][t][0], t) for t, v in now["teams"].items()), reverse=True)
    body = ""
    for label, rws, cls in (("Rising", [m for m in mv if m[0] > 0][:3], "up"), ("Falling", [m for m in mv if m[0] < 0][::-1][:3], "dn")):
        body += f'<div class="grp"><div class="lab {cls}">{label}</div>'
        for dr, dp, t in rws:
            body += f'<div class="mrow">{chip(t, 64)}<div><div class="nm" style="font-size:64px">{NM(t)}</div><div class="sub">{"Up" if dr > 0 else "Down"} to {ordinal(now["teams"][t][1])}</div></div><div class="big {cls}">{"+" if dr > 0 else "&minus;"}{abs(dr)}</div></div>'
        body += "</div>"
    pages.append(page(2, total, wk, f"Power rankings · Week {wk}", "Risers and fallers", body, glow(mv[0][2])))

    # 3 - three games
    games = [(g[4], tm["t"], g) for tm in S["teams"] for g in tm["games"] if g[0] == wk and not g[1]]
    best = max(games, key=lambda x: x[0]); wins = [x for x in games if x[2][3][0] == "W"]; ugly = min(wins, key=lambda x: x[0]) if wins else None
    live = [g for g in meta["live"] if g["season"] == y and g["week"] == wk and g["S"] is not None and g["S"] != 0.5]
    ups = sorted((((g["p"] if g["S"] == 1 else 1 - g["p"]), g) for g in live), key=lambda x: x[0])
    scored = lambda t, g: (t, g[2][3:], *map(int, g[3].split(" ")[1].split("-")))
    blocks = [("Game of the week", *scored(best[1], best[2]), f"Best game grade of the week ({best[0]:+.2f})")]
    if ups and ups[0][0] < 0.45:
        p, g = ups[0]; wn = g["home"] if g["S"] == 1 else g["away"]; ls = g["away"] if wn == g["home"] else g["home"]; a, b = sorted(map(int, g["score"].split("-")), reverse=True)
        blocks.append(("Biggest upset", wn, ls, a, b, f"The model gave them a {round(p * 100)}% chance"))
    if ugly and ugly[0] < 0.1: blocks.append(("Ugliest win", *scored(ugly[1], ugly[2]), f"Won, but graded {ugly[0]:+.2f}. A win's a win"))
    else:
        worst = min(games, key=lambda x: x[0]); blocks.append(("Worst showing", *scored(worst[1], worst[2]), f"Worst game grade of the week ({worst[0]:+.2f})"))
    body = ""
    for label, t, o, a, b, note in blocks:
        tc, tt = team_bg(t)
        body += f'<div class="card" style="--tc:{tc};--tt:{tt}"><div class="lab">{label}</div><div class="score">{a}&ndash;{b}</div><div class="who"><div class="nm">{NM(t)}</div><div class="sub">{"over" if a > b else "lost to"} the {NM(o)}</div></div><div class="note">{esc(note)}</div></div>'
    pages.append(page(3, total, wk, f"Week {wk} recap", "Best and worst", body, glow(best[1])))

    # 4 - model vs Vegas
    m_r = sum((g["p"] >= 0.5) == (g["S"] == 1) for _, g in ups); vg = [g for _, g in ups if g.get("line")]; v_r = sum((g["line"] > 0) == (g["S"] == 1) for g in vg)
    bt = meta["backtest"]; n = sum(r["games"] for r in bt); Mo = sum(r["model"] * r["games"] for r in bt) / n; V = sum(r["vegas"] * r["games"] for r in bt) / n
    X = lambda v: (v - 0.5) / 0.2 * 100
    lad = "".join(f'<div class="lrow"><div class="lab" style="color:{c}">{l}</div><div class="track"><i style="width:{X(v)}%;background:{c}"></i><b style="left:{X(v)}%;background:{c}"></b></div><div class="num" style="color:{c}">{v * 100:.1f}%</div></div>'
                  for l, v, c in (("Coin flip", 0.5, "#7d8794"), ("Picking the home team", 0.535, "#7d8794"), ("The model", Mo, "#3fd08f"), ("Vegas", V, "#f2f4f7")))
    body = f'<div class="recs"><div><div class="lab">The model</div><div class="big up">{m_r}-{len(ups) - m_r}</div></div><div><div class="lab">Vegas</div><div class="big">{v_r}-{len(vg) - v_r}</div></div></div><div class="ladder"><div class="lab up" style="margin-bottom:18px">Since {bt[0]["season"]}, every game</div>{lad}</div>'
    share = round((Mo - 0.535) / (V - 0.535) * 100)
    body += f'<div class="take">The model gets {share}% of the way from picking the home team to Vegas.</div>'
    pages.append(page(4, total, wk, f"Week {wk} picks", "Model vs. Vegas", body))

    # 5 - playoff stakes
    snap = next((w for w in reversed(W) if w.get("ifwin")), None); body = ""; st = []
    if snap:
        iw = snap["ifwin"]; st = sorted([t for t in iw if iw[t][0] - iw[t][1] >= 0.05], key=lambda t: iw[t][1] - iw[t][0])[:6]
        body = '<div class="shead"><div></div><div class="lab">Playoff odds</div><div class="lab up" style="text-align:right">If they win</div><div class="lab dn" style="text-align:right">If they lose</div></div>'
        for t in st:
            w_, l_, o, home = iw[t]
            body += f'<div class="srow">{chip(t, 64)}<div><div class="nm" style="font-size:54px">{NM(t)}</div><div class="sub">{"vs" if home else "at"} the {NM(o)}</div></div><div class="pct up">{round(w_ * 100)}%</div><div class="pct dn">{round(l_ * 100)}%</div></div>'
    pages.append(page(5, total, wk, f"Playoff race · Week {wk + 1}", "What's on the line", body, glow(st[0]) if st else "#3fd08f"))

    # 6 - the site
    body = '<div class="statement">The whole<br>league,<br>graded.</div><div class="list"><div>Rankings for all 32 teams</div><div>Playoff odds, seed by seed</div><div>A take on every team, every week</div><div>Picks locked before kickoff</div></div><div class="cta">Link in bio</div>'
    pages.append(page(6, total, wk, "", "", body, head=False))
    return y, wk, pages

async def render(pages, y, wk):
    out = os.path.join(SITE, "share", "carousel"); os.makedirs(out, exist_ok=True)
    tmp = os.path.join(ROOT, "assets", "_slide.html")
    async with async_playwright() as p:
        b = await (p.chromium.launch(channel="chrome") if os.environ.get("USE_SYSTEM_CHROME") else p.chromium.launch(args=["--allow-file-access-from-files"]))
        pg = await b.new_page(viewport=dict(width=1080, height=1350), device_scale_factor=2)
        for i, h in enumerate(pages, 1):
            open(tmp, "w").write(h); await pg.goto("file://" + tmp); await pg.evaluate("document.fonts.ready"); await pg.wait_for_timeout(150)
            path = os.path.join(out, f"{y}-w{wk}-{i}.png"); await pg.screenshot(path=path)
            Image.open(path).resize((1080, 1350), Image.LANCZOS).save(path)
        await b.close()
    os.remove(tmp)

def main():
    y, wk, pages = build(); asyncio.run(render(pages, y, wk)); print("made", len(pages), "slides for week", wk)

if __name__ == "__main__":
    main()

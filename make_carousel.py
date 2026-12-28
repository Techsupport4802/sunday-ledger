"""The weekly Instagram carousel: six 1080x1350 slides from the latest data, in the "No. 1 hero" style.

    python make_carousel.py

Slides: 1 the new No. 1 with teams 2-10 along the bottom, 2 the top 10 as team-color bands, 3 game of the
week (best game grade), 4 biggest upset (lowest pregame chance for a winner), 5 the six biggest swings in
playoff chances, 6 the closer. Writes site/share/carousel/<season>-w<week>-1.png ... -6.png.
Needs Playwright with Chromium and Pillow. Fonts come from assets/fonts so it looks the same everywhere.
"""
import json, os, re, asyncio, math, html
from playwright.async_api import async_playwright

ROOT = os.path.dirname(os.path.abspath(__file__)); SITE = os.path.join(ROOT, "site"); D = os.path.join(SITE, "data")
load = lambda n: json.load(open(os.path.join(D, n + ".json")))
JS = open(os.path.join(SITE, "common.js"), encoding="utf-8").read()
block = lambda start, end: JS[JS.index(start):JS.index(end, JS.index(start))]
TM = {m[0]: (m[1], m[2], m[3], m[4]) for m in re.findall(r'(\w+): \["([^"]+)", "([^"]+)", "(#\w{6})", "(#\w{6})"\]', block("const TEAMS", "};"))}
LN = {m[0]: m[1] for m in re.findall(r'(\w+): \["(#\w+)", "#\w+"\]', block("const LINE", "};"))}
BG = {m[0]: (m[1], m[2]) for m in re.findall(r'(\w+): \["(#\w+)", "(#\w+)"\]', block("const BADGE", "};"))}
fill = lambda t: BG.get(t, (LN[t], TM[t][3]))[0]
acc = lambda t: BG.get(t, (LN[t], TM[t][3]))[1]
FONTS = "file://" + os.path.join(ROOT, "assets", "fonts")
esc = html.escape

def lum(h):
    c = [int(h[i:i+2], 16)/255 for i in (1, 3, 5)]
    c = [v/12.92 if v <= 0.03928 else ((v+0.055)/1.055)**2.4 for v in c]
    return .2126*c[0] + .7152*c[1] + .0722*c[2]
tx = lambda c: "#0b0d12" if lum(c) > 0.33 else "#ffffff"
def shade(h, f):
    c = [max(0, min(255, int(int(h[i:i+2], 16)*f))) for i in (1, 3, 5)]; return "#%02x%02x%02x" % tuple(c)
grad = lambda c: f"linear-gradient(155deg,{shade(c,1.5)},{c} 55%,{shade(c,.6)})"
sg = lambda x: f"+{x:.1f}" if x > 0 else f"{x:.1f}"
ncdf = lambda x: 0.5*(1 + math.erf(x/math.sqrt(2)))
def pts(r):   # same as ptsVsAvg on the site
    p = 1/(1 + 10**(-(r - 1500)/400)); lo, hi = -6, 6
    for _ in range(40):
        m = (lo + hi)/2
        if ncdf(m) < p: lo = m
        else: hi = m
    return 13.5*(lo + hi)/2
tag = lambda t, k=1: f'<span class="tg" style="--f:{fill(t)};--s:{acc(t)};--k:{k}"><i style="color:{tx(fill(t))}">{t}</i></span>'
BRAND = lambda size=30: f'<span style="font:400 {size}px AB;font-style:italic;letter-spacing:-.5px">SUNDAY LEDGER</span>'

CSS = f"""
@font-face {{ font-family: AN; src: url('{FONTS}/Anton.ttf'); }}
@font-face {{ font-family: AB; src: url('{FONTS}/ArchivoBlack.ttf'); }}
@font-face {{ font-family: IN; src: url('{FONTS}/Inter-Medium.otf'); font-weight: 500; }}
@font-face {{ font-family: IN; src: url('{FONTS}/Inter-SemiBold.otf'); font-weight: 600; }}
@font-face {{ font-family: IN; src: url('{FONTS}/Inter-Bold.otf'); font-weight: 700; }}
@font-face {{ font-family: IN; src: url('{FONTS}/Inter-ExtraBold.otf'); font-weight: 800; }}
* {{ box-sizing: border-box; margin: 0; padding: 0; }}
body {{ width: 1080px; height: 1350px; overflow: hidden; font-family: IN; }}
.art {{ width: 1080px; height: 1350px; position: relative; overflow: hidden; color: #fff; }}
.tg {{ display: inline-grid; place-items: center; width: calc(92px*var(--k)); height: calc(52px*var(--k)); background: var(--f); box-shadow: inset calc(-13px*var(--k)) 0 0 var(--s), 0 0 0 1px #ffffff22; border-radius: calc(6px*var(--k)); transform: skewX(-12deg); flex: none; }}
.tg i {{ transform: skewX(12deg); font: italic 400 calc(24px*var(--k)) AB; margin-right: calc(11px*var(--k)); }}
.lab {{ font: 600 22px IN; opacity: .8; letter-spacing: 2px; }}
.stripes {{ position: absolute; inset: 0; background: repeating-linear-gradient(115deg, transparent 0 60px, #ffffff06 60px 120px); }}
"""

def frame(bg, body, n, wk, head=True):
    dots = "".join(f'<span style="width:{28 if i == n else 10}px;height:10px;border-radius:5px;background:{"#fff" if i == n else "#ffffff55"}"></span>' for i in range(1, 7))
    top = f'<div style="position:absolute;top:70px;left:70px;right:70px;display:flex;justify-content:space-between;align-items:center;z-index:2">{BRAND()}<span style="font:700 24px IN;letter-spacing:4px;opacity:.8">WEEK {wk}</span></div>' if head else ""
    return f'<div class="art" style="background:{bg}"><div class="stripes"></div>{top}{body}<div style="position:absolute;bottom:46px;left:70px;display:flex;gap:8px;z-index:2">{dots}</div></div>'

def build():
    y = load("meta")["current"]; W = load(f"weeks_{y}")["weeks"]
    full = [w for w in W if not w.get("partial")] or W
    now = full[-1]; wk = now["w"]; prev = next((w for w in reversed(W) if w["w"] == wk - 1), W[0])
    S = {t["t"]: t for t in load(f"season_{y}")["teams"]}
    rec = lambda t: f'{S[t]["w"]}-{S[t]["l"]}' + (f'-{S[t]["ti"]}' if S[t]["ti"] else "")
    order = sorted(now["teams"], key=lambda t: now["teams"][t][1])
    rank = lambda snap, t: snap["teams"][t][1]
    top = [dict(t=t, rank=rank(now, t), mv=rank(prev, t) - rank(now, t), pts=pts(now["teams"][t][0])) for t in order[:10]]
    games = {k: g for k, g in load(f"breakdowns_{y}")["games"].items() if k.startswith(f"{y}_{wk:02d}_")}
    pages = []

    # 1: the new No. 1
    r0 = top[0]; t0 = r0["t"]
    strip = "".join(f'<div class="s" style="background:{fill(r["t"])};color:{tx(fill(r["t"]))}"><b>{r["rank"]}</b><span>{r["t"]}</span><i>{sg(r["pts"])}</i></div>' for r in top[1:])
    mv0 = "▲" + str(r0["mv"]) if r0["mv"] > 0 else "▼" + str(-r0["mv"]) if r0["mv"] < 0 else "–"
    nm = TM[t0][1].upper(); fs = min(210, int(950 / (max(len(TM[t0][0]), len(nm)) * 0.53)))
    pages.append(frame(grad(fill(t0)), f'''<div style="position:absolute;top:150px;right:-30px;font:400 820px/1 AN;color:#ffffff10">1</div>
<div style="position:absolute;top:300px;left:70px;font:700 34px IN;letter-spacing:6px;color:{acc(t0)}">POWER RANKINGS · NO. 1</div>
<div style="position:absolute;top:350px;left:64px;font:400 {fs}px/0.86 AN">{esc(TM[t0][0].upper())}<br>{esc(nm)}</div>
<div style="position:absolute;top:750px;left:70px;display:flex;gap:44px">
<div><div style="font:400 84px AN;color:{acc(t0)}">{sg(r0["pts"])}</div><div class="lab">PTS VS AVERAGE</div></div>
<div><div style="font:400 84px AN">{rec(t0)}</div><div class="lab">RECORD</div></div>
<div><div style="font:400 84px AN">{mv0}</div><div class="lab">FROM LAST WEEK</div></div></div>
<div style="position:absolute;bottom:110px;left:0;right:0;display:grid;grid-template-columns:repeat(9,1fr);height:200px">{strip}</div>
<style>.s{{display:flex;flex-direction:column;justify-content:center;align-items:center;gap:6px;border-right:1px solid #00000030}} .s b{{font:400 38px AN;opacity:.7}} .s span{{font:italic 400 30px AB}} .s i{{font:700 20px IN;font-style:normal}}</style>''', 1, wk))

    # 2: the top 10 as team-color bands
    bands = "".join(f'<div class="b" style="background:{fill(r["t"])};color:{tx(fill(r["t"]))}"><span class="n">{r["rank"]}</span><span class="t">{esc(TM[r["t"]][1].upper())}</span><span class="rc">{rec(r["t"])}</span><span class="p">{sg(r["pts"])}</span><span class="st" style="background:{acc(r["t"])}"></span></div>' for r in top)
    pages.append(f'''<div class="art" style="background:#0b0f17"><div style="height:250px;padding:70px 70px 0"><div style="display:flex;justify-content:space-between;align-items:center">{BRAND()}<span style="font:700 24px IN;letter-spacing:4px;opacity:.8">WEEK {wk}</span></div>
<div style="font:400 112px/1 AN;margin-top:22px">THE TOP 10</div></div>{bands}
<style>.b{{position:relative;height:110px;display:grid;grid-template-columns:90px 1fr 120px 150px;align-items:center;padding:0 60px 0 70px}} .b .n{{font:400 56px AN;opacity:.7}} .b .t{{font:400 66px/1 AN;letter-spacing:.5px}} .b .rc{{font:700 24px IN;opacity:.75}} .b .p{{font:400 60px AN;text-align:right}} .b .st{{position:absolute;right:0;top:0;bottom:0;width:22px}}</style></div>''')

    # 3 and 4: game of the week and biggest upset
    def side(k, g):
        _, _, a, h = k.split("_"); hw = g["hs"] > g["as_"]
        win, los = (h, a) if hw else (a, h); ws, ls = (g["hs"], g["as_"]) if hw else (g["as_"], g["hs"])
        wg = g["home"]["grade"] if hw else g["away"]["grade"]; chance = g["E"] if hw else 1 - g["E"]
        return win, los, ws, ls, wg, chance
    decided = {k: g for k, g in games.items() if g["hs"] != g["as_"]}
    gotw = max(decided, key=lambda k: max(decided[k]["home"]["grade"], decided[k]["away"]["grade"]))
    rest = [k for k in decided if k != gotw]
    upset = min(rest, key=lambda k: side(k, decided[k])[5])
    def moved(t):
        a, b = rank(prev, t), rank(now, t)
        return f"up from No. {a}" if b < a else f"down from No. {a}" if b > a else "same spot as last week"
    def score_slide(n, k, label, chance_first):
        win, los, ws, ls, wg, ch = side(k, decided[k])
        fs = min(150, int(540 / (max(len(TM[win][1]), len(TM[los][1])) * 0.53)))
        row = lambda t, sc, dim: f'<div style="display:flex;align-items:center;gap:34px;height:190px;{"opacity:.45" if dim else ""}">{tag(t,1.5)}<span style="font:400 {fs}px/1 AN">{esc(TM[t][1].upper())}</span><span style="margin-left:auto;font:400 190px/1 AN">{sc}</span></div>'
        stats = [(f"{ch*100:.0f}%", f"MODEL GAVE {win}"), (f"{wg:+.2f}", "GAME GRADE")]
        if not chance_first: stats.reverse()
        st = "".join(f'<div><div style="font:400 84px AN;{"color:" + acc(win) if i == 0 else ""}">{v}</div><div class="lab">{lb}</div></div>' for i, (v, lb) in enumerate(stats))
        tiles = "".join(f'<div style="background:{fill(t)};color:{tx(fill(t))};box-shadow:inset -16px 0 0 {acc(t)};display:flex;flex-direction:column;justify-content:center;padding:0 50px"><span style="font:italic 400 30px AB">{t}</span><span style="font:400 54px/1.1 AN">NOW NO. {rank(now, t)}</span><span style="font:600 22px IN;opacity:.8">{moved(t)}</span></div>' for t in (win, los))
        return frame(grad(fill(win)), f'''<div style="position:absolute;top:300px;left:70px;font:700 34px IN;letter-spacing:6px;color:{acc(win)}">{label}</div>
<div style="position:absolute;top:360px;left:70px;right:70px">{row(win, ws, False)}<div style="border-top:3px solid #ffffff40;margin:6px 0"></div>{row(los, ls, True)}</div>
<div style="position:absolute;top:790px;left:70px;display:flex;gap:64px">{st}</div>
<div style="position:absolute;bottom:110px;left:0;right:0;height:200px;display:grid;grid-template-columns:1fr 1fr">{tiles}</div>''', n, wk)
    pages.append(score_slide(3, gotw, "GAME OF THE WEEK", False))
    pages.append(score_slide(4, upset, "BIGGEST UPSET", True))

    # 5: playoff chances, the six biggest swings
    sw = sorted(now["odds"], key=lambda t: -abs(now["odds"][t][0] - prev["odds"].get(t, now["odds"][t])[0]))[:6]
    sw.sort(key=lambda t: -now["odds"][t][0])
    def band(t):
        a, b = prev["odds"][t][0], now["odds"][t][0]
        return f'''<div class="b"><div class="hd"><span class="t">{esc(TM[t][1].upper())}</span><span class="p">{b*100:.0f}%</span><span class="d" style="color:{"#4ade80" if b > a else "#f87171"}">{"▲" if b > a else "▼"} {abs(b-a)*100:.0f}</span></div><div class="tr"><div class="fill" style="width:{b*100}%;background:{LN[t]}"></div><span class="was" style="left:{a*100}%"></span></div></div>'''
    pages.append(f'''<div class="art" style="background:#0b0f17"><div style="height:300px;padding:70px 70px 0"><div style="display:flex;justify-content:space-between;align-items:center">{BRAND()}<span style="font:700 24px IN;letter-spacing:4px;opacity:.8">WEEK {wk}</span></div>
<div style="font:400 112px/1 AN;margin-top:22px">PLAYOFF CHANCES</div><div style="font:600 26px IN;opacity:.7;margin-top:8px">The six biggest swings this week · white line = last week</div></div>{"".join(band(t) for t in sw)}
<div style="position:absolute;bottom:46px;left:70px;display:flex;gap:8px">{"".join(f'<span style="width:{28 if i == 5 else 10}px;height:10px;border-radius:5px;background:{"#fff" if i == 5 else "#ffffff55"}"></span>' for i in range(1, 7))}</div>
<style>.b{{padding:0 70px;height:158px}} .hd{{display:grid;grid-template-columns:1fr auto 120px;align-items:baseline;gap:20px}} .t{{font:400 64px/1 AN}} .p{{font:400 72px/1 AN}} .d{{font:800 30px IN;text-align:right}} .tr{{position:relative;height:34px;background:#ffffff12;border-radius:6px;margin-top:14px}} .fill{{height:100%;border-radius:6px}} .was{{position:absolute;top:-8px;bottom:-8px;width:6px;background:#fff;margin-left:-3px;border-radius:3px}}</style></div>''')

    # 6: the closer
    strip = "".join(f'<div style="background:{fill(t)}"></div>' for t in sorted(LN))
    pages.append(frame(grad("#12844a"), f'''<div style="position:absolute;top:120px;right:-60px;font:italic 400 760px/1 AB;color:#ffffff0d">SL</div>
<div style="position:absolute;top:300px;left:70px;font:700 34px IN;letter-spacing:6px;color:#bbf7d0">EVERY DAY AT</div>
<div style="position:absolute;top:350px;left:64px;font:400 168px/0.88 AN">SUNDAY<br>LEDGER<span style="color:#bbf7d0">.ORG</span></div>
<div style="position:absolute;top:740px;left:70px;right:70px;display:grid;grid-template-columns:1fr 1fr;gap:16px 40px;font:400 54px/1 AN"><span>PREVIEWS</span><span>BREAKDOWNS</span><span>HOT TAKES</span><span>PLAYOFF ODDS</span></div>
<div style="position:absolute;bottom:110px;left:0;right:0;height:90px;display:grid;grid-template-columns:repeat(32,1fr)">{strip}</div>''', 6, wk))
    return pages, y, wk

async def render(pages, y, wk):
    out = os.path.join(SITE, "share", "carousel"); os.makedirs(out, exist_ok=True)
    tmp = os.path.join(out, "_slide.html")
    async with async_playwright() as p:
        b = await (p.chromium.launch(channel="chrome", args=["--allow-file-access-from-files"]) if os.environ.get("USE_SYSTEM_CHROME") else p.chromium.launch(args=["--allow-file-access-from-files"]))
        pg = await b.new_page(viewport=dict(width=1080, height=1350))
        for i, h in enumerate(pages, 1):
            open(tmp, "w").write(f"<!doctype html><meta charset=utf-8><style>{CSS}</style>{h}")
            await pg.goto("file://" + tmp); await pg.evaluate("document.fonts.ready"); await pg.wait_for_timeout(150)
            await pg.screenshot(path=os.path.join(out, f"{y}-w{wk}-{i}.png"))
        await b.close()
    os.remove(tmp)
    print(f"carousel: {len(pages)} slides in site/share/carousel/{y}-w{wk}-*.png")

def main():
    pages, y, wk = build(); asyncio.run(render(pages, y, wk))

if __name__ == "__main__":
    main()

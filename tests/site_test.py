"""Clicks through every page of the site on phone and desktop sizes. Exits 1 on any error, blank table or error banner.
Usage: python -m http.server 8765 --directory site &  then  python tests/site_test.py"""
import asyncio, sys
from playwright.async_api import async_playwright
BASE = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8765/"
problems = []
# Walks every visible text element, finds the first solid background behind it, and returns any pair under WCAG AA:
# 4.5:1 for normal text, 3:1 for large text (24px, or 18.5px bold).
CONTRAST = """() => {
  const rgb = (c) => { const m = c.match(/[\\d.]+/g); return m ? m.map(Number) : null; };
  const lum = ([r, g, b]) => [r, g, b].map((v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; }).reduce((s, v, i) => s + v * [0.2126, 0.7152, 0.0722][i], 0);
  const bgOf = (el) => { for (let e = el; e; e = e.parentElement) { const c = rgb(getComputedStyle(e).backgroundColor); if (c && (c.length < 4 || c[3] > 0.9)) return c; } return [255, 255, 255]; };
  const out = [], seen = new Set();
  for (const el of document.querySelectorAll("body *")) {
    if (![...el.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim())) continue;
    const r = el.getBoundingClientRect(), cs = getComputedStyle(el);
    if (!r.width || !r.height || cs.visibility === "hidden" || +cs.opacity === 0 || el.closest(".hide,[hidden],option,select")) continue;
    let o = 1; for (let e = el; e; e = e.parentElement) o *= +getComputedStyle(e).opacity; if (o < 0.5) continue; // disabled controls
    const fg = rgb(cs.color), bg = bgOf(el), a = fg[3] ?? 1, mix = fg.slice(0, 3).map((v, i) => v * a + bg[i] * (1 - a));
    const x = lum(mix), y = lum(bg.slice(0, 3)), ratio = (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05);
    const size = parseFloat(cs.fontSize), big = size >= 24 || (size >= 18.5 && +cs.fontWeight >= 700);
    if (ratio < (big ? 3 : 4.5)) { const k = el.className + "|" + cs.color + "|" + bg; if (!seen.has(k)) { seen.add(k); out.push(`${ratio.toFixed(2)} "${el.textContent.trim().slice(0, 30)}" (${el.tagName.toLowerCase()}.${el.className})`); } }
  }
  return out;
}"""
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for nm, kw in (("phone", dict(viewport=dict(width=390, height=844), is_mobile=True, has_touch=True)), ("desktop", dict(viewport=dict(width=1280, height=900)))):
            ctx = await b.new_context(**kw, accept_downloads=True); pg = await ctx.new_page(); errs = []
            pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("console", lambda m: m.type == "error" and "favicon" not in m.text and errs.append(m.text))
            async def check(where, sel=None, need=1):
                await pg.wait_for_timeout(150)
                if await pg.query_selector("#loaderr"): problems.append(f"{nm} {where}: error banner " + await pg.inner_text("#loaderr"))
                if sel:
                    n = len(await pg.query_selector_all(sel))
                    if n < need: problems.append(f"{nm} {where}: only {n} of {sel}")
                while errs: problems.append(f"{nm} {where}: {errs.pop()}")
            await pg.goto(BASE + "index.html"); await pg.wait_for_selector("#tbl tr.click", timeout=8000); await check("rankings load", "#tbl tr.click", 32)
            seasons = await pg.eval_on_selector_all("#season option", "o => o.map(x => x.value)")
            for y in seasons:
                await pg.select_option("#season", y); await pg.wait_for_function(f"location.search.includes('season={y}')", timeout=15000); await pg.wait_for_timeout(100)
                weeks = await pg.eval_on_selector_all("#week option", "o => o.map(x => x.value)")
                for wk in (weeks if y in (seasons[0], "2023") else [weeks[0], weeks[len(weeks) // 2], weeks[-1]]):
                    await pg.select_option("#week", wk)
                    for v in ("power", "grade"):
                        await pg.click(f"#tabs button[data-v={v}]"); await check(f"rankings {y} wk{wk} {v}", "#tbl tr" if v != "odds" else None, 33 if v != "odds" else 0)
            await pg.select_option("#season", seasons[0]); await pg.click("#tabs button[data-v=power]")
            await pg.click("#tbl tr.click"); await check("expand team", ".gl span", 4)
            await pg.click("#tbl tr.click >> nth=0"); await check("collapse team")
            for t in ["ARI","ATL","BAL","BUF","CAR","CHI","CIN","CLE","DAL","DEN","DET","GB","HOU","IND","JAX","KC","LA","LAC","LV","MIA","MIN","NE","NO","NYG","NYJ","PHI","PIT","SF","SEA","TB","TEN","WAS"]:
                await pg.goto(BASE + f"team.html?t={t}&y={seasons[0]}"); await pg.wait_for_timeout(350); await check(f"team {t}", "#games tr", 10)
            for y in ("2006", "2017", "2020"):
                await pg.goto(BASE + f"team.html?t=LV&y={y}"); await pg.wait_for_timeout(350); await check(f"team LV {y}", "#games tr", 10)
            await pg.select_option("#team", "SF"); await pg.wait_for_timeout(300); await check("team picker", "#games tr", 10)
            await pg.goto(BASE + "customize.html"); await pg.wait_for_timeout(2500); await check("customize", "#tbl tr", 33)
            for i in range(1, 7):
                await pg.click(f"#presets button:nth-child({i})"); await pg.wait_for_timeout(500); await check(f"preset {i}", "#tbl tr", 33)
            await pg.click("#lock"); await check("lock and test", "#testafter:not(.hide)", 1)
            await pg.fill("#c_K", "90"); await pg.dispatch_event("#c_K", "input"); await pg.wait_for_timeout(400); await check("slider"); await check("test hides after slider", "#testbefore:not(.hide)", 1)
            await pg.select_option("#season", "2010"); await pg.wait_for_timeout(300); await check("customize season", "#tbl tr", 33)
            await pg.goto(BASE + "picks.html?tab=log"); await pg.wait_for_timeout(800); await pg.click("section[data-v=log] .fold summary"); await pg.wait_for_timeout(200); await check("picks", "#tbl tr", 2)
            await pg.goto(BASE + "how.html"); await pg.wait_for_timeout(800); await check("how", "#work1 tr", 5)
            for mode in ("gut", "blind"):
                for y in (seasons[0], "2012"):
                    await pg.goto(BASE + f"{mode}.html"); await pg.wait_for_timeout(600); await pg.select_option("#season", y); await pg.wait_for_timeout(300); await pg.click("#go")
                    sel = "#pair .pickcard" if mode == "gut" else "#pair button"
                    for i in range(22):
                        if i == 3: await pg.click("#undo"); continue
                        if i == 5: await pg.click("#skip"); continue
                        if not await pg.is_visible("#play"): break
                        els = await pg.query_selector_all(sel); await els[i % 2].click(); await pg.wait_for_timeout(40)
                    await check(f"{mode} {y} done", "#list tr", 33)
                    if not await pg.is_visible("#done"): problems.append(f"{nm} {mode} {y}: never reached results")
                    async with pg.expect_download() as dl: await pg.click("#share")
                    await dl.value; await check(f"{mode} share")
                    await pg.click("#more"); await pg.wait_for_timeout(200); await check(f"{mode} more", sel, 2)
                    await pg.goto(BASE + f"{mode}.html"); await pg.wait_for_timeout(500); await pg.click("#resume"); await pg.wait_for_timeout(300); await check(f"{mode} resume", "#list tr", 33)
            for href in ("index.html", "columns.html"):
                await pg.goto(BASE + "how.html"); await pg.wait_for_timeout(300)
                await pg.click(f"nav.menu a[href='{href}']"); await pg.wait_for_timeout(500); await check(f"nav {href}")
            # front page lead story and side cards
            await pg.goto(BASE + "index.html"); await pg.wait_for_selector("#tbl tr.click", timeout=8000); await pg.wait_for_timeout(500)
            if len((await pg.inner_text("#story h1")).strip()) < 10: problems.append(f"{nm}: front page headline is empty")
            await check("front page story", "#story .side .card", 1)
            # columns: the archive, and the newest column if there is one
            await pg.goto(BASE + "columns.html"); await pg.wait_for_timeout(600); await check("columns page")
            first = await pg.query_selector(".arch a")
            if first:
                await first.click(); await pg.wait_for_timeout(800); await check("column page", ".prose p", 1)
            # team notes, if the newest column has them
            import json, urllib.request
            try: cols = json.loads(urllib.request.urlopen(BASE + "data/columns.json").read())
            except Exception: cols = []
            noted = next((c for c in cols if c.get("notes")), None)
            if noted:
                tm = sorted(noted["notes"])[0]
                await pg.goto(BASE + f"column.html?c={noted['slug']}"); await pg.wait_for_timeout(900)
                await pg.select_option("#np select", tm); await check("column team dropdown", "#np .note p", 1)
                await pg.goto(BASE + f"team.html?t={tm}&y={noted['season']}&tab=news"); await pg.wait_for_timeout(900); await check("team news tab", "#newsl li", 1)
                await pg.click("#ttabs button[data-v=ov]"); await check("team overview tab", "#games tr", 10)
                if noted["season"] == cols[0]["season"]:
                    await pg.goto(BASE + f"index.html?season={noted['season']}&week={noted['week']}"); await pg.wait_for_selector("#tbl tr.click", timeout=8000)
                    await pg.click(f"#tbl tr.click[data-t={tm}]"); await check("rankings note", ".tnote", 1)
            # playoff picture: this season's projection, both conferences, and a past season's bracket
            await pg.goto(BASE + "playoffs.html"); await pg.wait_for_timeout(1500)
            if await pg.is_visible("#proj"):
                await check("playoff projection", "#seeds .seed", 6)
                await pg.click("#conf button[data-c=NFC]"); await pg.wait_for_timeout(300); await check("playoff NFC", "#odds tr", 17)
                opts = await pg.eval_on_selector_all("#week option", "o => o.map(x => x.value)")
                if len(opts) > 1: await pg.select_option("#week", opts[0]); await pg.wait_for_timeout(300); await check("playoff earlier week", "#seeds .seed", 6)
            for yy in ("2024", "2007"):
                await pg.select_option("#season", yy); await pg.wait_for_timeout(1200); await check(f"bracket {yy}", "#rounds .game", 11)
            # What's at stake and a matchup page
            await pg.goto(BASE + "playoffs.html"); await pg.wait_for_timeout(1500)
            first = await pg.query_selector("#stakes a.stake")
            if first:
                await first.click(); await pg.wait_for_timeout(1500); await check("matchup from stakes", "#cmp tr", 8)
            await pg.goto(BASE + "matchup.html?g=2025_01_DAL_PHI"); await pg.wait_for_timeout(1200); await check("matchup past game", "#cmp tr", 8)
            # record book tabs
            await pg.goto(BASE + "records.html"); await pg.wait_for_timeout(1200)
            for tab, sel in (("games", "#best_games tr"), ("seasons", "#streaks tr"), ("upsets", "#missed tr")):
                await pg.click(f"#rtabs button[data-v={tab}]"); await pg.wait_for_timeout(200); await check(f"records {tab}", sel, 10)
            # follow a team: star on its page, then it shows on the front page; unfollow again
            await pg.goto(BASE + "team.html?t=DET"); await pg.wait_for_timeout(900); await pg.click("#fol"); await pg.wait_for_timeout(200)
            await pg.goto(BASE + "index.html"); await pg.wait_for_selector("#tbl tr.click", timeout=8000); await pg.wait_for_timeout(600); await check("your teams", "#yours .card", 1)
            await pg.goto(BASE + "team.html?t=DET"); await pg.wait_for_timeout(900); await pg.click("#fol"); await pg.wait_for_timeout(200)
            # picks scoreboard renders (with or without picks yet)
            await pg.goto(BASE + "picks.html"); await pg.wait_for_timeout(1200)
            for tab, sel, n in (("week", "#ptabs button", 4), ("log", "#kpis .card", 4), ("record", "#bt .bar", 4), ("dante", "#vkpis .card", 4)):
                await pg.click(f"#ptabs button[data-v={tab}]"); await pg.wait_for_timeout(200); await check(f"picks {tab}", sel, n)
            # Play tabs link the three games
            await pg.goto(BASE + "customize.html"); await pg.wait_for_timeout(1500)
            for href in ("gut.html", "blind.html", "customize.html"):
                await pg.click(f"nav.pagetabs a[href='{href}']"); await pg.wait_for_timeout(1500); await check(f"play tab {href}", "nav.pagetabs a.on", 1)
            # theme switch: flips, survives a reload, and team charts redraw without errors
            for page in ("index.html", "team.html?t=SEA"):
                await pg.goto(BASE + page); await pg.wait_for_timeout(700)
                t0 = await pg.evaluate("document.documentElement.dataset.theme"); await pg.click("#tog"); await pg.wait_for_timeout(200)
                t1 = await pg.evaluate("document.documentElement.dataset.theme")
                await pg.reload(); await pg.wait_for_timeout(700); t2 = await pg.evaluate("document.documentElement.dataset.theme")
                if not (t0 != t1 == t2): problems.append(f"{nm} theme switch on {page}: {t0} -> {t1} -> after reload {t2}")
                await check(f"theme switch {page}")
                await pg.click("#tog"); await pg.wait_for_timeout(200)
            # contrast: every bit of text on every page, in both themes, against what's actually behind it
            for th in ("light", "dark"):
                await pg.evaluate(f"localStorage.setItem('sl_theme', '{th}')")
                for page in ("index.html", "index.html?view=grade", "index.html?view=odds", "team.html?t=SF", "team.html?t=PIT", "team.html?t=NYJ", "customize.html", "gut.html", "blind.html", "how.html", "picks.html", "picks.html?tab=record", "picks.html?tab=dante", "columns.html", "playoffs.html", "playoffs.html?season=2024", "records.html", "records.html?tab=upsets"):
                    await pg.goto(BASE + page); await pg.wait_for_timeout(900)
                    if "index" in page: await pg.click("#tbl tr.click")
                    bad = await pg.evaluate(CONTRAST)
                    for x in bad[:3]: problems.append(f"{nm} {th} {page}: low contrast {x}")
            await ctx.close()
        await b.close()
    print("PROBLEMS:", len(problems)); [print(" ", x) for x in problems[:40]]
    if problems: sys.exit(1)
asyncio.run(main())

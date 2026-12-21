"""Clicks through every page of the site on phone and desktop sizes. Exits 1 on any error, blank table or error banner.
Usage: python -m http.server 8765 --directory site &  then  python tests/site_test.py"""
import asyncio, sys
from playwright.async_api import async_playwright
BASE = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8765/"
problems = []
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
                    for v in ("power", "grade", "odds"):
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
            await pg.goto(BASE + "picks.html"); await pg.wait_for_timeout(800); await check("picks", "#tbl tr", 2)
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
            for link in ("Rankings", "How"):
                await pg.goto(BASE + "how.html"); await pg.wait_for_timeout(300)
                await pg.click(f"nav.menu a[href='{'index.html' if link == 'Rankings' else 'how.html'}']"); await pg.wait_for_timeout(500); await check(f"nav {link}")
            await ctx.close()
        await b.close()
    print("PROBLEMS:", len(problems)); [print(" ", x) for x in problems[:40]]
    if problems: sys.exit(1)
asyncio.run(main())

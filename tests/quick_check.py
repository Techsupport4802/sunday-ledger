"""Fast check for small changes: loads the pages you name on phone and desktop, in light and dark,
and reports script errors, error banners and text under the contrast standard. Runs the four passes in parallel.

    python -m http.server 8765 --directory site &
    python tests/quick_check.py index.html picks.html?tab=log     # or no pages for a short default list
"""
import asyncio, re, sys, os
from playwright.async_api import async_playwright
HERE = os.path.dirname(os.path.abspath(__file__))
CONTRAST = eval(re.search(r'CONTRAST = (""".*?""")', open(os.path.join(HERE, "site_test.py")).read(), re.S).group(1))
BASE = os.environ.get("BASE", "http://localhost:8765/")
PAGES = sys.argv[1:] or ["index.html", "playoffs.html", "picks.html", "team.html?t=SF", "matchup.html?a=LA&h=SEA", "columns.html"]
problems = []
async def run(b, vw, th):
    ctx = await b.new_context(viewport=dict(width=vw, height=900), color_scheme=th); pg = await ctx.new_page(); errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    for u in PAGES:
        await pg.goto(BASE + u); await pg.wait_for_timeout(1000)
        if await pg.query_selector("#loaderr"): problems.append(f"{vw} {th} {u}: error banner")
        for x in (await pg.evaluate(CONTRAST))[:3]: problems.append(f"{vw} {th} {u}: low contrast {x}")
        while errs: problems.append(f"{vw} {th} {u}: {errs.pop()}")
    await ctx.close()
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        await asyncio.gather(*[run(b, vw, th) for vw in (390, 1280) for th in ("light", "dark")])
        await b.close()
    print("PROBLEMS:", len(problems)); [print(" ", x) for x in problems]
    sys.exit(1 if problems else 0)
asyncio.run(main())

"""Index the weekly columns in site/columns into site/data/columns.json.

Each column is a markdown file named like 2026-w15.md that starts with a few settings:

    ---
    title: The 49ers are still the team to beat
    dek: One sentence under the headline.
    season: 2026
    week: 15
    date: 2026-12-22
    by: Your name (optional)
    ---
    The column, in plain paragraphs. **bold**, *italic*, [links](team.html?t=SF), ## subheads and > quotes work.

    ## Teams
    ARI: A sentence or two on Arizona.
    ATL: ...one line per team, all 32. A note can run onto the next line until the next team code.

The team notes show on each team's News tab, under each team in the rankings, and in a dropdown on the column page.

Files starting with an underscore (like _template.md) are skipped. Netlify runs this on every deploy,
so a column edited or added on GitHub shows up on its own. Standard library only.
"""
import json, os, re, sys

ROOT = os.path.dirname(os.path.abspath(__file__))
SRC, OUT = os.path.join(ROOT, "site", "columns"), os.path.join(ROOT, "site", "data", "columns.json")

TEAMS = set("ARI ATL BAL BUF CAR CHI CIN CLE DAL DEN DET GB HOU IND JAX KC LA LAC LV MIA MIN NE NO NYG NYJ PHI PIT SF SEA TB TEN WAS".split())

def split_notes(text, name):
    """Splits off the '## Teams' section: returns (column body, {team: note})."""
    parts = re.split(r"(?im)^##\s*teams\s*$", text, maxsplit=1)
    body, notes, cur = parts[0].strip(), {}, None
    if len(parts) > 1:
        for line in parts[1].splitlines():
            m = re.match(r"\s*([A-Za-z]{2,3})\s*[:\-\u2013\u2014]\s*(.*)$", line)
            if m and m.group(1).upper() in TEAMS:
                cur = m.group(1).upper()
                if cur in notes and notes[cur]: raise ValueError(f"{name}: {cur} has two notes")
                notes[cur] = m.group(2).strip()
            elif m and len(m.group(1)) <= 3 and m.group(1).isupper():
                raise ValueError(f"{name}: '{m.group(1)}' isn't a team code (use ARI, ATL, ... LA for the Rams, LAC, LV, WAS)")
            elif line.strip() and cur:
                notes[cur] = (notes[cur] + " " + line.strip()).strip()
    return body, {k: v for k, v in notes.items() if v}

def photo_code(code, name):
    """The photo line holds a Getty Images embed code, pasted as one line. Anything else is rejected so a bad paste can't break the page."""
    code = code.strip()
    if not code: return ""
    if "gettyimages.com" not in code: raise ValueError(f"{name}: 'photo:' should be the embed code from Getty Images (the </> Embed button), pasted on one line")
    return code

def parse(path):
    text = open(path, encoding="utf-8").read().replace("\r\n", "\n")
    m = re.match(r"---\n(.*?)\n---\n?(.*)", text, re.S)
    if not m: raise ValueError(f"{os.path.basename(path)}: needs the --- settings block at the top")
    head = {}
    for line in m.group(1).splitlines():
        if ":" in line:
            k, v = line.split(":", 1); head[k.strip().lower()] = v.strip()
    for k in ("title", "season", "week"):
        if not head.get(k): raise ValueError(f"{os.path.basename(path)}: missing '{k}:'")
    body, notes = split_notes(m.group(2).strip(), os.path.basename(path))
    first = next((p for p in re.split(r"\n\s*\n", body) if p.strip() and not p.lstrip().startswith(("#", ">"))), "")
    plain = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", re.sub(r"\*+", "", first)).strip()
    return {"slug": os.path.basename(path)[:-3], "title": head["title"], "dek": head.get("dek", ""), "photo": photo_code(head.get("photo", ""), os.path.basename(path)), "season": int(head["season"]),
            "week": int(head["week"]), "date": head.get("date", ""), "by": head.get("by", ""), "excerpt": plain[:320], "lede": first.strip(), "words": len(body.split()) + sum(len(v.split()) for v in notes.values()),
            "notes": notes, "missing": sorted(TEAMS - set(notes))}

def esc(x):
    return x.replace("&", "&amp;").replace('"', "&quot;").replace("<", "&lt;").replace(">", "&gt;").replace("*", "")

def static_pages(cols):
    """One plain page per column (site/col-<slug>.html) so link previews show its headline and image.
    Link-preview bots don't run scripts, so the title and image have to be in the HTML itself."""
    site = os.path.join(ROOT, "site"); tpl = open(os.path.join(site, "column.html"), encoding="utf-8").read()
    keep = set()
    for c in cols:
        img = f"share/{c['slug']}.png" if os.path.exists(os.path.join(site, "share", c["slug"] + ".png")) else "og.png"
        desc = esc(c["dek"] or c["excerpt"])[:300]; url = f"https://sundayledger.org/col-{c['slug']}.html"
        h = re.sub(r"<title>.*?</title>", f"<title>{esc(c['title'])} | The Sunday Ledger</title>", tpl, count=1, flags=re.S)
        h = re.sub(r'<meta name="description"[^>]*>', f'<meta name="description" content="{desc}">', h, count=1)
        h = h.replace('<meta property="og:image" content="https://sundayledger.org/og.png">',
                      f'<meta property="og:image" content="https://sundayledger.org/{img}"><meta property="og:title" content="{esc(c["title"])}">'
                      f'<meta property="og:description" content="{desc}"><meta property="og:type" content="article"><meta property="og:url" content="{url}"><link rel="canonical" href="{url}">')
        h = h.replace('<script src="common.js"></script>', f'<script>window.SLUG = "{c["slug"]}";</script>\n<script src="common.js"></script>', 1)
        name = f"col-{c['slug']}.html"; keep.add(name)
        open(os.path.join(site, name), "w", encoding="utf-8").write(h)
    for f in os.listdir(site):
        if f.startswith("col-") and f.endswith(".html") and f not in keep: os.remove(os.path.join(site, f))

def sitemap(cols):
    """site/sitemap.xml: the main pages, all 32 team pages and every column, so search engines find them."""
    teams = "ARI ATL BAL BUF CAR CHI CIN CLE DAL DEN DET GB HOU IND JAX KC LA LAC LV MIA MIN NE NO NYG NYJ PHI PIT SF SEA TB TEN WAS".split()
    pages = ["", "rankings.html", "playoffs.html", "picks.html", "columns.html", "records.html", "how.html", "customize.html", "gut.html", "blind.html"]
    urls = [f"https://sundayledger.org/{p}" for p in pages] + [f"https://sundayledger.org/team.html?t={t}" for t in teams] + [f"https://sundayledger.org/col-{c['slug']}.html" for c in cols]
    xml = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "".join(f"  <url><loc>{u.replace('&', '&amp;')}</loc></url>\n" for u in urls) + "</urlset>\n"
    open(os.path.join(ROOT, "site", "sitemap.xml"), "w").write(xml)

def main():
    cols, bad = [], []
    for f in sorted(os.listdir(SRC)) if os.path.isdir(SRC) else []:
        if f.endswith(".md") and not f.startswith("_"):
            try: cols.append(parse(os.path.join(SRC, f)))
            except ValueError as e: bad.append(str(e))
    cols.sort(key=lambda c: (c["season"], c["week"], c["date"]), reverse=True)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(cols, open(OUT, "w"), indent=1, ensure_ascii=False)
    static_pages(cols)
    sitemap(cols)
    print(f"{len(cols)} column(s) indexed")
    for c in cols:
        if c["missing"]: print(f"  {c['slug']}: no note yet for {', '.join(c['missing'])}")
    for b in bad: print("SKIPPED", b)
    if bad: sys.exit(1)

if __name__ == "__main__":
    main()

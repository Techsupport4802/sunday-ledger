"""Index everything written for the site (site/columns/*.md) into site/data/columns.json.

Every piece is one markdown file. The weekly column is one type; features, analysis, previews and recaps
are the others. Extra settings for any piece:

    type: feature            column (the default), feature, analysis, preview or recap
    teams: CAR, CIN          team tags: the piece shows on those teams' News tabs
    status: draft            not listed anywhere; builds a private preview page instead (see the printout)

A column also needs season: and week:. Every other type needs date:. Live graphics go on a line of their own:
{{rating CAR}}, {{odds CAR}}, {{matchup HOU PHI}} (away first) and {{top 10}}. A Getty embed code pasted
as its own paragraph becomes a photo in the text.

(Original notes on the weekly column follow.)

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
import json, os, re, sys, hashlib

TYPES = {"column": "The column", "feature": "Feature", "analysis": "Analysis", "preview": "Preview", "recap": "Breakdown", "take": "Hot take"}
EMBED = re.compile(r"^\{\{\s*(rating|odds|matchup|top|scoreboard)(?:\s+([^}]*))?\}\}$")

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
            k, v = line.split(":", 1); v = v.strip()
            if len(v) > 1 and v[0] == v[-1] and v[0] in "\"'": v = v[1:-1]   # quotes are optional
            head[k.strip().lower()] = v
    name = os.path.basename(path)
    typ = (head.get("type") or "column").lower()
    if typ not in TYPES: raise ValueError(f"{name}: type should be one of {', '.join(TYPES)}")
    need = ("title", "season", "week") if typ == "column" else ("title", "date")
    for k in need:
        if not head.get(k): raise ValueError(f"{name}: missing '{k}:'")
    if head.get("date") and not re.match(r"^\d{4}-\d{2}-\d{2}$", head["date"]): raise ValueError(f"{name}: date should look like 2026-12-21")
    if not head.get("season"):   # January and February games belong to the season that started the fall before
        y, mo = int(head["date"][:4]), int(head["date"][5:7]); head["season"] = str(y - 1 if mo <= 2 else y)
    tags = [t.strip().upper() for t in head.get("teams", "").replace(";", ",").split(",") if t.strip()]
    for t in tags:
        if t not in TEAMS: raise ValueError(f"{name}: '{t}' in teams: isn't a team code")
    body, notes = split_notes(m.group(2).strip(), name)
    for para in re.split(r"\n\s*\n", body):
        p = para.strip()
        if p.startswith("{{"):
            e = EMBED.match(p)
            if not e: raise ValueError(f"{name}: '{p[:40]}' isn't a graphic I know. Use {{{{rating CAR}}}}, {{{{odds CAR}}}}, {{{{matchup HOU PHI}}}}, {{{{top 10}}}} or {{{{scoreboard}}}}")
            args = (e.group(2) or "").upper().split()
            if e.group(1) == "scoreboard" and args: raise ValueError(f"{name}: {p} takes no team codes")
            if e.group(1) in ("rating", "odds") and (len(args) != 1 or args[0] not in TEAMS): raise ValueError(f"{name}: {p} needs one team code")
            if e.group(1) == "matchup" and (len(args) != 2 or any(a not in TEAMS for a in args)): raise ValueError(f"{name}: {p} needs two team codes, away first")
            if e.group(1) == "top" and not (len(args) == 1 and args[0].isdigit() and 1 <= int(args[0]) <= 32): raise ValueError(f"{name}: {p} needs a number from 1 to 32")
        elif "gettyimages.com" in p and not p.startswith("<a id="): raise ValueError(f"{name}: a photo in the text should be the whole Getty embed code as its own paragraph")
    first = next((p for p in re.split(r"\n\s*\n", body) if p.strip() and not p.lstrip().startswith(("#", ">", "{{", "<a id="))), "")
    plain = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", re.sub(r"\*+", "", first)).strip()
    draft = head.get("status", "").lower() == "draft"
    words = len([w for w in re.sub(r"(?m)^(\{\{.*\}\}|<a id=.*)$", "", body).split()])
    return {"slug": name[:-3], "type": typ, "label": TYPES[typ], "teams": tags, "draft": draft, "learn": str(head.get("learn", "")).lower() in ("yes", "true", "1"), "token": hashlib.sha1(("sl-preview:" + name[:-3]).encode()).hexdigest()[:12] if draft else "", "title": head["title"], "dek": head.get("dek", ""), "photo": photo_code(head.get("photo", ""), os.path.basename(path)), "card": photo_code(head.get("card", ""), os.path.basename(path)), "season": int(head["season"]),
            "week": int(head["week"]) if head.get("week") else None, "date": head.get("date", ""), "by": head.get("by", ""), "excerpt": plain[:320], "lede": first.strip(), "words": words + sum(len(v.split()) for v in notes.values()),
            "notes": notes, "missing": sorted(TEAMS - set(notes)) if typ == "column" else []}

def esc(x):
    return x.replace("&", "&amp;").replace('"', "&quot;").replace("<", "&lt;").replace(">", "&gt;").replace("*", "")

def static_pages(cols, drafts=()):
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
    for c in drafts:   # private previews: unlisted, kept out of search engines, built from drafts.json
        h = re.sub(r"<title>.*?</title>", f"<title>Preview: {esc(c['title'])} | The Sunday Ledger</title>", tpl, count=1, flags=re.S)
        h = h.replace("<head>", '<head><meta name="robots" content="noindex, nofollow">', 1)
        h = h.replace('<script src="common.js"></script>', f'<script>window.SLUG = "{c["slug"]}"; window.DRAFT = true;</script>\n<script src="common.js"></script>', 1)
        name = f"preview-{c['token']}.html"; keep.add(name)
        open(os.path.join(site, name), "w", encoding="utf-8").write(h)
    for f in os.listdir(site):
        if (f.startswith("col-") or f.startswith("preview-")) and f.endswith(".html") and f not in keep: os.remove(os.path.join(site, f))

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
    cols.sort(key=lambda c: (c["date"] or f"{c['season']}-99", c["season"], c["week"] or 0), reverse=True)
    for c in cols:   # teams with an in-depth breakdown that week don't need a short note in the column
        if c["type"] == "column":
            covered = {t for r in cols if r["type"] == "recap" and not r["draft"] and r["season"] == c["season"] and r["week"] == c["week"] for t in r["teams"]}
            c["missing"] = [t for t in c["missing"] if t not in covered]
    drafts = [c for c in cols if c["draft"]]; cols = [c for c in cols if not c["draft"]]
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(cols, open(OUT, "w"), indent=1, ensure_ascii=False)
    json.dump(drafts, open(os.path.join(os.path.dirname(OUT), "drafts.json"), "w"), indent=1, ensure_ascii=False)
    static_pages(cols, drafts)
    sitemap(cols)
    print(f"{len(cols)} piece(s) published")
    for c in drafts: print(f"  draft {c['slug']}: preview at https://sundayledger.org/preview-{c['token']}.html")
    for c in cols + drafts:
        if c["missing"]: print(f"  {c['slug']}: no note yet for {', '.join(c['missing'])}")
    for b in bad: print("SKIPPED", b)
    if bad: sys.exit(1)

if __name__ == "__main__":
    main()

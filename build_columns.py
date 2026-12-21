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

Files starting with an underscore (like _template.md) are skipped. Netlify runs this on every deploy,
so a column edited or added on GitHub shows up on its own. Standard library only.
"""
import json, os, re, sys

ROOT = os.path.dirname(os.path.abspath(__file__))
SRC, OUT = os.path.join(ROOT, "site", "columns"), os.path.join(ROOT, "site", "data", "columns.json")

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
    body = m.group(2).strip()
    first = next((p for p in re.split(r"\n\s*\n", body) if p.strip() and not p.lstrip().startswith(("#", ">"))), "")
    plain = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", re.sub(r"\*+", "", first)).strip()
    return {"slug": os.path.basename(path)[:-3], "title": head["title"], "dek": head.get("dek", ""), "season": int(head["season"]),
            "week": int(head["week"]), "date": head.get("date", ""), "by": head.get("by", ""), "excerpt": plain[:320], "words": len(body.split())}

def main():
    cols, bad = [], []
    for f in sorted(os.listdir(SRC)) if os.path.isdir(SRC) else []:
        if f.endswith(".md") and not f.startswith("_"):
            try: cols.append(parse(os.path.join(SRC, f)))
            except ValueError as e: bad.append(str(e))
    cols.sort(key=lambda c: (c["season"], c["week"], c["date"]), reverse=True)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(cols, open(OUT, "w"), indent=1, ensure_ascii=False)
    print(f"{len(cols)} column(s) indexed")
    for b in bad: print("SKIPPED", b)
    if bad: sys.exit(1)

if __name__ == "__main__":
    main()

"""Fast checks on site/data before anything is published. Exits 1 if a file would break the site."""
import json, glob, os, sys
bad = []
def strict(path):
    try: return json.loads(open(path).read(), parse_constant=lambda c: (_ for _ in ()).throw(ValueError(f"{c} in file")))
    except Exception as e: bad.append(f"{os.path.basename(path)}: {e}")
meta = strict("site/data/meta.json") or {}
for y in meta.get("seasons", []):
    s = strict(f"site/data/season_{y}.json"); w = strict(f"site/data/weeks_{y}.json")
    if s and len(s["teams"]) != 32: bad.append(f"season_{y}: {len(s['teams'])} teams")
    if s and any(g[4] is None for t in s["teams"] for g in t["games"]): bad.append(f"season_{y}: a game has no grade")
    if w and (not w["weeks"] or any(len(x["teams"]) != 32 for x in w["weeks"])): bad.append(f"weeks_{y}: missing weeks or teams")
g = strict("site/data/games.json")
if g and len(g["games"]) < 5000: bad.append("games.json looks short")
for f in glob.glob("site/data/*.json"): strict(f)
print("data check:", "OK" if not bad else bad); sys.exit(1 if bad else 0)

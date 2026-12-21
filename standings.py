"""Quality standings: good win 1, bad win 1/2, good loss 1/2, bad loss 0. Every game still hands out exactly one point."""
from rankings2 import *
DIV = {"AFC East": "BUF MIA NE NYJ", "AFC North": "BAL CIN CLE PIT", "AFC South": "HOU IND JAX TEN", "AFC West": "DEN KC LAC LV", "NFC East": "DAL NYG PHI WAS", "NFC North": "CHI DET GB MIN", "NFC South": "ATL CAR NO TB", "NFC West": "ARI LA SEA SF"}
D = {t: k for k, v in DIV.items() for t in v.split()}
Q = T.copy(); Q["div"] = Q.index.map(D); Q["conf"] = Q["div"].str[:3]; Q["n"] = Q.W + Q.Lo + Q["T"]
Q["wl"] = Q.W + .5 * Q["T"]; Q["quality"] = Q["Good win"] + .5 * (Q["Bad win"] + Q["Good loss"] + Q["Tie"])
assert abs(Q.quality.sum() - len(pl)) < 1e-9
def seeds(col):
    out = {}
    for c, g in Q.groupby("conf"):
        g = g.assign(p=g[col] / g.n).sort_values(["p", "resume"], ascending=False)     # ties broken by résumé points, not the NFL's rules
        win = g.groupby("div", sort=False).head(1); rest = g.drop(win.index).head(3)
        for i, t in enumerate(list(win.index) + list(rest.index)): out[t] = i + 1
    return out
Q["seed_wl"], Q["seed_q"] = pd.Series(seeds("wl")), pd.Series(seeds("quality")); Q["diff"] = Q.quality - Q.wl
if __name__ == "__main__": print(Q.sort_values(["conf", "quality"], ascending=[True, False])[["conf", "wl", "Good win", "Bad win", "Good loss", "Bad loss", "quality", "diff", "seed_wl", "seed_q"]].to_string())

# The Sunday Ledger: how articles get made

Dante Cericola runs the site. Claude drafts, Dante reads, adds his takes and approves. Nothing goes public without his OK.

## Weekly schedule (Phoenix time)

| Day | Piece | Type |
|---|---|---|
| Monday | Hot take reacting to Sunday (scores only, no play-by-play needed) | take |
| Tuesday | Three in-depth breakdowns of the week's best games (play-by-play is in by Tuesday), plus Dante's weekly column (he writes the notes) | recap / column |
| Wednesday | Three previews of the week's best games (run `python3 tools/preview_picker.py <week>`) | preview |
| Thursday | Picks day: model vs. Vegas for the week, Dante's picks against the model, the season scoreboard between them | analysis |
| Friday | The feature: the week's best story, built out | feature |
| Saturday | Upset Watch: the underdogs with the best real chance, or where the model thinks Vegas is most wrong. Give the model's number for every pick and call a 47-53% game a coin flip in plain words | analysis |
| Sunday | No article. Game day. | |

Plus **hot takes** (type `take`) twice a week, Monday and Friday: short, opinionated, a clear stance in the headline, backed by one or two model numbers. Spicy is fine; wrong is not. Every number must be real.

Explainers about how the model works get `learn: yes` so they show on the How it works page.

## Front matter

```
type: column | feature | analysis | preview | recap | take
title: ...          # previews: "Rams (8-6) at Seahawks (9-5)", ties only when nonzero
dek: one sentence
date: YYYY-MM-DD    # the day it should appear; future dates stay hidden until 5am Phoenix that day
season: 2026
week: 16            # when it's tied to a week
teams: LA, SEA      # tags, team codes
status: draft       # remove only after Dante approves
learn: yes          # optional, explainers only
photo: <Getty embed code>
```

Live graphics on their own line: `{{rating SEA}}`, `{{odds SEA}}`, `{{matchup LA SEA}}` (away first), `{{top 5}}`, `{{scoreboard}}` (Dante vs. the model vs. Vegas, season record and week by week; use it in every Thursday picks piece).

## Voice

Casual, Dante's voice, like a smart fan talking, but written with style: a punchy first line that hooks, varied sentence length (some short ones that land), vivid verbs, a little attitude and humor, and a kicker at the end. Short paragraphs. Opinions are fine. Section heads should have personality ("Built to last", "The fine print"), not labels. No recaps of stats people can get anywhere; say what the numbers mean.
Avoid AI-sounding writing: no em dashes, no "not just X but Y" / "it's not X, it's Y", no "pivotal / crucial / testament / underscores / showcases / vibrant", no padding lists of three, no "In conclusion", no puffed-up significance. Plain "is" and "has".

## Headlines

No quotation marks around headlines. Write them like a sports desk: plain, specific, active. Breakdowns are "Winner 24, Loser 20: what decided it" (one clear clause). Previews are "Team (W-L) at Team (W-L)".

## Breakdowns and the weekly column

Each week's in-depth breakdowns (type `recap`, same season and week as the column) show at the top of that week's column, and the team picker links to them. Teams covered by a breakdown don't get a short note in the column; Dante writes short notes for every other team. `build_columns.py` lists which teams still need a note.

## Owning misses

When a prediction goes badly (an Upset Watch shutout, a feature whose team gets blown out), say so in that week's Thursday piece or a short standalone. Give the record, separate coin flips from real misses, and say what the model learned. No excuses.

## Facts

Every number comes from `site/data` (season_2026.json, weeks_2026.json, breakdowns_2026.json, meta.json, games.json) or a tool run on it.

Every game review (recap) names specific key moments from the game: the scoring plays, turnovers and late swings that decided it, with the quarter or clock time. Take them from the nflverse play-by-play the model is built from (`play_by_play_<season>.parquet`, the `desc`, `wpa` and `yardline_100` columns). Names on plays come from those descriptions; in a fumble, the name in parentheses after FUMBLES is the player who forced it, not the one who lost it. The play-by-play only gives initials, so look up each player's full name in nflverse's `roster_weekly_<season>.csv` (match team, week, jersey number and last name) and use it on first mention, last name after that. Check each one before sending. Don't invent injuries, quotes or player facts; if a draft needs one, ask Dante. Use a player name only if the data or a Getty caption shows it.

## Photos

Every piece needs a photo before it's published. Grab it while drafting, not after.

- Breakdowns (recaps) show no photo in the article, but they still need a `card:` line (same Getty embed format as `photo:`). The card photo is only used for the thumbnail on the home page and lists.
- Everything else gets a `photo:` line.
- Prefer wide (landscape) photos: tall ones look bad as thumbnails. Don't reuse a photo another piece already uses.

Getty embeds only (free for non-commercial use, credit stays visible). Find a recent in-game photo on gettyimages.com (editorial, sort newest), click Embed, copy the id, sig and item number into the `photo:` line in the same format as existing articles. No photos from team sites, ESPN or Google Images, and no team logos.

## Nightly drafts

Before drafting a slot, check `site/columns/` for a draft already written for it (same date, or same type and week). If one exists, don't write a second: recheck every number in it against the latest data, fix what changed, and send Dante the preview link with a note on what moved.

## Publishing

1. Write the draft in `site/columns/`, run `python3 build_columns.py` (prints the preview link), then the full test (start `python3 -m http.server 8765` in `site/`, run `python3 tests/site_test.py`; push only when it reports `PROBLEMS: 0`).
2. Commit and push to main. Netlify deploys in about a minute.
3. Send Dante the preview links and ask him to approve.
4. After he says yes, delete the `status: draft` line, rebuild, test, push.

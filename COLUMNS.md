# Writing the weekly column

The front page leads with your column for the latest finished week. Any week without one, it shows a headline the site writes from the numbers, so it never looks empty.

## Each week

1. **Tuesday:** the model updates itself in the morning.
2. **Get the brief.** Ask Claude for this week's brief, or run `python brief.py`. It lists the top 10 and who moved, the best and worst game grades, ugly wins and good losses, upsets, how the picks did against Vegas, playoff odds swings, and next week's biggest model-vs-Vegas gaps. Every number matches the site.
3. **Write.** Copy `site/columns/_template.md` to a new file named for the week, like `site/columns/2026-w16.md`, fill in the settings at the top, and write underneath.
4. **Publish.** Commit the file on GitHub (the website editor works from a phone: open `site/columns`, then Add file, then Create new file). Netlify rebuilds in about a minute and the column becomes the lead story. Fix a typo the same way: edit the file and commit.

## The settings block

```
---
title: The headline
dek: One sentence under the headline.
season: 2026
week: 16
date: 2026-12-29
by: Your byline, or leave it blank
---
```

`title`, `season` and `week` are required. If one is missing, Netlify's build fails and the site keeps the last good version, so nothing breaks in public.

## Style

Casual, in your own voice, the way you'd talk about it. Skip anything readers can get anywhere else: final scores, stat lines, game recaps. Spend the words on substance: what it means, why it happened, who's for real and who isn't, what to watch next. The model's own numbers (game grades, power ranks, playoff odds, where it disagrees with Vegas) are fair game, because nobody else has them, but use them to back a take, not as the take.

## Team notes

Under the column, add a `## Teams` line, then one note per team, starting with its code:

```
## Teams
ARI: A sentence or two.
ATL: ...
```

The template already lists all 32 codes. A note can wrap onto a second line; it runs until the next team code. The Rams are `LA`, the Chargers `LAC`, the Raiders `LV`, Washington `WAS`. A code the site doesn't know stops the build, and the old version stays up until it's fixed. A missing team is fine: the build lists who's missing, and that team's spot says there's no note this week.

The notes show in three places: a team dropdown under the column (on the front page and the column page), the News tab on each team page, and inside each team's row when you tap it in the rankings.

## Formatting

A blank line between paragraphs. `**bold**`, `*italic*`, `[link text](team.html?t=SF)`, `## Subhead` and `> quote` all work.

## Which column leads

The newest column for the current season shows on the front page while its week is the latest finished week (or later). Once the next week's games are all played, the front page switches back to the automatic headline until the next column is up. Every column stays in the archive at /columns.html.

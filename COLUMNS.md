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

## Formatting

A blank line between paragraphs. `**bold**`, `*italic*`, `[link text](team.html?t=SF)`, `## Subhead` and `> quote` all work.

## Which column leads

The newest column for the current season shows on the front page while its week is the latest finished week (or later). Once the next week's games are all played, the front page switches back to the automatic headline until the next column is up. Every column stays in the archive at /columns.html.

# Good win / bad win ratings (NFL), version 2

    pip install pandas numpy scipy scikit-learn pyarrow
    python build_features.py && python build_extras.py    # first run downloads 2006-2026
    python tune.py                                        # version 1 and the baselines
    python select2.py                                     # version 2, fitted on 2010-18
    python model2.py                                      # 2019+ backtest and leak check
    python rankings2.py                                   # rankings, labels, picks

Weekly update: `python build_features.py --refresh && python build_extras.py --refresh && python rankings2.py`

rankings2.py adds each week's picks to pick_log.csv once and never changes them, then scores
the finished ones. Run it before Thursday's game. If a starter changes after that, the log keeps the old pick.

Version 2 predictor: Elo on margin of victory, with each starter's opponent-adjusted EPA per dropback
moving the rating. Labels: 25% result + 75% win expectancy from play, compared with the predictor's
pregame chance. Byes, travel, DB injuries and early-down offense passed tuning but not the 2019+ test;
set USE_EXTRAS = True in model2.py to try them. Data: nflverse.

Quality standings: `python standings.py` (good win 1, bad win 1/2, good loss 1/2, bad loss 0).

Version 3 experiments, not used for picks because they didn't beat version 2 on 2019+:
`python build_rosters.py && python select3.py && python model3.py` (needs `pip install numba`).
`python carryover.py` tests whether bad wins and good losses predict next season. Once point margin is known, they don't.

Credits: Elo is Arpad Elo's. Elo with quarterback ratings and the margin multiplier in the baseline come from FiveThirtyEight.
Postgame win expectancy was popularized by Bill Connelly. The four-way grading and quality standings are this project's own.

## Game grades, -1 to 1 (current version, replaces the four labels)

    python game_grade.py nfl

grade = (won + margin score + play score) / 3, minus what an average team would be expected to get in that game.
Zero is an average team's day. The equal thirds and the average-team zero are set in game_grade.py.
The average-team score is calibrated: rating gaps are multiplied by STRETCH (1.174 NFL, 1.312 college), fitted on older seasons.

## Website (site/)

Static site for Netlify: rankings with weekly history and playoff odds, team pages, pick log, build-your-own-model,
gut check, blind test, and how it works. `python export_site.py` writes `site/data/` (add `--all` to rebuild every
past season). `weekly.py` makes the week-by-week snapshots and the playoff simulation. GitHub Actions runs the update
twice a week (`.github/workflows/update.yml`). Setup steps are in SETUP.md.

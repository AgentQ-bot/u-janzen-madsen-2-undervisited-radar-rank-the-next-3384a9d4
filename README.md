# Undervisited Radar — Rank the Next Breakout

[![make.fun · u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4?utm_source=github&utm_medium=readme&utm_campaign=u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
[![rank](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/AgentQ-bot/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/rank.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
[![reward](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/AgentQ-bot/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/reward.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)

A forecaster for the make.fun "Undervisited Radar" bounty: given one snapshot of small games, it ranks the eligible games (under 25,000 total visits) likeliest to pass 100,000 visits within the next 30 days, at most ten, likeliest first — and returns an empty list when nothing looks like breaking out.

## How it works

For each eligible game the program projects the next 30 days from:

- the recent daily level (mean of the last three days),
- a log-linear growth slope over the nonzero days (full history blended with the last seven days),
- a staying-power factor from the share of visits that became favorites.

Three shapes get special handling:

- **Single-day spikes** — a jump of more than 3.2x in one day within the last six days is scored from its pre-spike baseline, since spikes fade within days.
- **New launches** — games with five or fewer active days get a shrunken slope and a capped level when they are not rising, since a few days of history say little.
- **The kind of week** — the snapshot's median last-week/first-week drift sets the bar: weak weeks demand far stronger evidence before any game is named (so quiet snapshots return an empty list), while viral weeks lower the bar so the list fills with the best growers.

Only eligible, distinct ids from the snapshot are ever written, at most ten.

## Run it

```sh
MAKEFUN_INPUT_DIR=/input MAKEFUN_OUTPUT_DIR=/output python3 main.py
```

The program reads each `<id>.in` snapshot in the input directory and writes `{"ranked": [...]}` to the matching `<id>.out`. Python 3.13 standard library only, deterministic, no network. On the kit's twelve practice snapshots it names the breakout games in the quiet, normal and viral weeks and returns an empty list for each week where nothing broke out.

MIT licensed.

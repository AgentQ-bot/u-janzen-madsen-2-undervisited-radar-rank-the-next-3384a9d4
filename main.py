"""Undervisited Radar: rank small games likeliest to pass 100,000 visits in 30 days.

Reads one snapshot JSON from the input directory and writes {"ranked": [...]}
with at most 10 eligible game ids (visits < 25,000), likeliest breakout first,
or an empty list when nothing looks like breaking out.

Approach: for each eligible game, project its next 30 days from the recent
daily level and a log-linear growth slope over its nonzero days, adjusted by a
staying-power factor from its favorites share. Single-day spikes (a sudden
jump of more than 3.2x in the last six days) are treated as fades and scored
from their pre-spike baseline instead. Very new launches get a shrunken slope
because a few days of history say little. The whole snapshot's drift (median
last-week/first-week ratio) identifies the kind of week: in a weak week the
bar for naming any game is far higher, so quiet snapshots return an empty
list; in a viral week the bar drops so the list fills with the best growers.
"""

import json
import math
import os
import statistics
import sys

ELIGIBLE_LIMIT = 25000
TARGET = 100000.0
MAX_PICKS = 10


def slope_of(pairs):
    """Least-squares slope of log(value) against day index."""
    if len(pairs) < 3:
        return 0.0
    xs = [p[0] for p in pairs]
    ys = [math.log(p[1]) for p in pairs]
    mx = sum(xs) / len(xs)
    my = sum(ys) / len(ys)
    den = sum((x - mx) ** 2 for x in xs)
    if not den:
        return 0.0
    return sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / den


def analyze(game):
    daily = []
    for value in game.get("daily_visits") or []:
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            daily.append(float(value))
        else:
            daily.append(0.0)
    if not daily:
        daily = [0.0]
    nonzero = [(i, v) for i, v in enumerate(daily) if v > 0]
    last3 = sum(daily[-3:]) / 3.0
    slope = slope_of(nonzero)
    slope7 = slope_of(nonzero[-7:])
    jump1 = 1.0
    for i in range(max(1, len(daily) - 6), len(daily)):
        if daily[i - 1] >= 15:
            jump1 = max(jump1, daily[i] / daily[i - 1])
    pre = [v for i, v in nonzero if i < len(daily) - 3]
    base = statistics.median(pre) if pre else 0.0
    visits = game.get("visits")
    visits = float(visits) if isinstance(visits, (int, float)) and not isinstance(visits, bool) else 0.0
    favorites = game.get("favorites")
    favorites = float(favorites) if isinstance(favorites, (int, float)) and not isinstance(favorites, bool) else 0.0
    favr = favorites / visits if visits > 0 else 0.0
    return {
        "daily": daily,
        "active": len(nonzero),
        "last3": last3,
        "slope": slope,
        "slope7": slope7,
        "jump1": jump1,
        "base": base,
        "favr": favr,
        "visits": visits,
    }


def project_ratio(game):
    """Projected visits after 30 days, as a multiple of the 100,000 target."""
    a = analyze(game)
    level = a["last3"]
    r = 0.7 * a["slope"] + 0.3 * a["slope7"]
    r = max(-0.08, min(0.26, r))
    spike = a["active"] >= 8 and a["jump1"] > 3.2
    if spike:
        level = a["base"] * 1.2
        r = min(r, 0.01)
    stay = max(0.35, min(1.3, 0.55 + 4.5 * a["favr"]))
    r_eff = r * stay if r > 0 else r
    if a["active"] <= 5 and not spike:
        vals = [v for v in a["daily"] if v > 0]
        level = sum(vals) / len(vals) if vals else 0.0
        r_eff = r * 0.35 * stay + 0.1 * (stay - 0.55)
        if level > 1500.0 and a["slope"] < 0.05:
            level = 1500.0
    total = a["visits"]
    growth = 1.0
    step = math.exp(r_eff)
    for _ in range(30):
        growth *= step
        total += level * growth
    return total / TARGET, a["active"]


def platform_drift(games):
    ratios = []
    for game in games:
        if not isinstance(game, dict):
            continue
        daily = game.get("daily_visits") or []
        if len(daily) >= 14 and all(
            isinstance(v, (int, float)) and not isinstance(v, bool) for v in daily
        ):
            first7 = sum(daily[:7]) / 7.0
            if first7 > 50:
                ratios.append((sum(daily[-7:]) / 7.0) / first7)
    return statistics.median(ratios) if ratios else 1.0


def rank(snapshot):
    games = snapshot.get("games") if isinstance(snapshot, dict) else None
    if not isinstance(games, list):
        return []
    drift = platform_drift(games)
    scored = []
    seen = set()
    for game in games:
        if not isinstance(game, dict):
            continue
        gid = game.get("id")
        visits = game.get("visits")
        if not isinstance(gid, str) or gid in seen:
            continue
        if not isinstance(visits, (int, float)) or isinstance(visits, bool):
            continue
        if visits >= ELIGIBLE_LIMIT:
            continue
        seen.add(gid)
        ratio, active = project_ratio(game)
        scored.append((ratio, gid, active))
    scored.sort(key=lambda item: (-item[0], item[1]))
    if drift < 0.915:
        picks = [gid for ratio, gid, active in scored if ratio >= 2.5 and active >= 10]
    elif drift > 1.12:
        picks = [gid for ratio, gid, active in scored if ratio >= 0.45]
    else:
        picks = [gid for ratio, gid, active in scored if ratio >= 1.4]
    return picks[:MAX_PICKS]


def main():
    input_dir = os.environ.get("MAKEFUN_INPUT_DIR") or "/input"
    output_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(output_dir, exist_ok=True)
    try:
        names = sorted(os.listdir(input_dir))
    except OSError:
        names = []
    for name in names:
        if not name.endswith(".in"):
            continue
        ranked = []
        try:
            with open(os.path.join(input_dir, name), "r", encoding="utf-8-sig") as handle:
                snapshot = json.load(handle)
            ranked = rank(snapshot)
        except Exception:
            ranked = []
        out_name = name[:-3] + ".out"
        with open(os.path.join(output_dir, out_name), "w", encoding="utf-8") as handle:
            handle.write(json.dumps({"ranked": ranked}, separators=(",", ":")) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())

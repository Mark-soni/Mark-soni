"""Render the profile trophy from the same public calendar visitors see."""

import re
import subprocess
from datetime import date, timedelta
from itertools import groupby
from pathlib import Path


def calendar(query=""):
    return subprocess.check_output([
        "curl", "--fail", "--silent", "--show-error", "--max-time", "25",
        "--retry", "1", f"https://github.com/users/Mark-soni/contributions{query}",
    ], encoding="utf-8")


def activity(html):
    cells = re.findall(r'data-date="([\d-]+)"[^>]*data-level="([0-4])"', html)
    days = {date.fromisoformat(d): level != "0" for d, level in cells}
    if len(days) < 365 or (max(days) - min(days)).days + 1 != len(days):
        raise ValueError("Incomplete contribution calendar")
    return days


def best_streak(days):
    runs = (list(run) for active, run in groupby(sorted(days), days.get) if active)
    best = max(runs, key=len)
    start, end = best[0], best[-1]
    label = f"{start:%b} {start.day}"
    if start.year != end.year:
        label += f", {start.year}"
    return len(best), f"{label} – {end:%b} {end.day}, {end.year}"


def render():
    html = calendar()
    year = activity(html)
    total = re.search(r'([\d,]+)\s+contributions?\s+in the last year', html)
    if not total or int(total[1].replace(",", "")) < sum(year.values()):
        raise ValueError("Invalid contribution total")

    # Include completed years so a past achievement survives a break or a new year.
    history = {}
    for y in range(2026, min(year).year + 1):
        if date(y, 1, 1) >= min(year):
            break
        past = activity(calendar(f"?from={y}-01-01&to={y}-12-31"))
        last_needed = min(date(y, 12, 31), min(year) - timedelta(days=1))
        if date(y, 1, 1) not in past or last_needed not in past:
            raise ValueError(f"Incomplete history for {y}")
        history.update(past)
    history.update(year)
    streak, period = best_streak(history)
    if streak < 211:
        raise ValueError("Known streak missing from public calendar")
    svg = Path(__file__).with_suffix(".svg").read_text(encoding="utf-8")
    values = dict(streak=streak, period=period, days=sum(year.values()), total=total[1])
    for key, value in values.items():
        svg = svg.replace("{{" + key + "}}", str(value))
    return svg


if __name__ == "__main__":
    Path("achievement.svg").write_text(render(), encoding="utf-8", newline="\n")

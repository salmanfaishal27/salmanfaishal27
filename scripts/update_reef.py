"""Draw assets/reef.svg: one coral per week of GitHub contributions.

Uses only the Python standard library. Needs GH_TOKEN and GH_LOGIN.
"""
import datetime as dt
import json
import math
import os
import random
import urllib.request
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "assets" / "reef.svg"
WIDTH, HEIGHT, FLOOR = 320, 100, 86
CORALS = [("#ff8f7a", "#d8545f"), ("#ffc67e", "#e08a4a"), ("#8fe0dc", "#4aa7b5"),
          ("#e79ad0", "#a9579d"), ("#b7a4f5", "#7a63c7")]
QUERY = """query($login: String!) { user(login: $login) { contributionsCollection {
  contributionCalendar { totalContributions weeks {
    contributionDays { date contributionCount } } } } } }"""


def fetch_weeks(login, token):
    """Return (total, [(first_date, count), ...]) for the last year."""
    body = json.dumps({"query": QUERY, "variables": {"login": login}}).encode()
    request = urllib.request.Request(
        "https://api.github.com/graphql", data=body,
        headers={"Authorization": f"Bearer {token}", "User-Agent": "profile-reef"})
    with urllib.request.urlopen(request, timeout=30) as response:
        data = json.load(response)
    if data.get("errors") or not (data.get("data") or {}).get("user"):
        raise RuntimeError(f"GitHub API error: {data.get('errors')}")
    calendar = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    weeks = [(w["contributionDays"][0]["date"],
              sum(day["contributionCount"] for day in w["contributionDays"]))
             for w in calendar["weeks"]]
    return calendar["totalContributions"], weeks


def rect(x, y, w, h, color, extra=""):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{color}" {extra}/>'


def coral(x, height, palette):
    """A branching coral, `height` pixels tall, five pixels wide."""
    light, dark = palette
    top = FLOOR - height
    parts = [rect(x + 2, top, 1, height, light), rect(x + 3, top + 1, 1, height - 1, dark)]
    for i, y in enumerate(range(top + 3, FLOOR - 2, 5)):
        side = x if i % 2 else x + 4
        parts.append(rect(min(side, x + 2), y + 2, 3, 1, dark))
        parts.append(rect(side, y, 1, 3, light))
    return "".join(parts)


def fish(y, seconds, delay, body, fin, left=False):
    shape = (rect(2, 1, 6, 4, body) + rect(3, 0, 3, 1, fin) + rect(0, 0, 2, 2, fin)
             + rect(0, 4, 2, 2, fin) + rect(1, 2, 1, 2, fin) + rect(6, 2, 1, 1, "#1a1a3a"))
    if left:
        shape = f'<g transform="translate(9 0) scale(-1 1)">{shape}</g>'
    direction = "swim-left" if left else "swim"
    return (f'<g transform="translate(0 {y})"><g class="{direction}" '
            f'style="animation-duration:{seconds}s;animation-delay:-{delay}s">{shape}</g></g>')


def draw(total, weeks):
    rng = random.Random(27)
    water = ["#2b6f86", "#27647f", "#235977", "#204e6e", "#1d4364", "#1b3a5a", "#193150", "#182a47"]
    band = math.ceil(HEIGHT / len(water))
    parts = [rect(0, i * band, WIDTH, band, color) for i, color in enumerate(water)]
    for i in range(1, len(water)):
        parts += [rect(x, i * band - 1, 2, 1, water[i]) for x in range(0, WIDTH, 4)]
    for x in (40, 118, 205, 270):
        parts.append(f'<path class="ray" style="animation-delay:-{x % 5}s" fill="#d6fff5" '
                     f'd="M{x} 0h14l-22 {FLOOR}h-20z"/>')
    parts += [rect(0, FLOOR, WIDTH, HEIGHT - FLOOR, "#d9a066"), rect(0, FLOOR, WIDTH, 1, "#f1c58a")]
    parts += [rect(rng.randrange(WIDTH), rng.randrange(FLOOR + 2, HEIGHT), 2, 1, "#b87f4e")
              for _ in range(70)]
    weeks = weeks[-53:]
    peak = max([count for _, count in weeks] + [1])
    left = (WIDTH - len(weeks) * 5.8) / 2
    for i, (date, count) in enumerate(weeks):
        x = round(left + i * 5.8)
        if count:
            art = coral(x, 6 + round(40 * math.sqrt(count / peak)), CORALS[i % len(CORALS)])
        else:
            art = rect(x + 1, FLOOR - 2, 3, 2, "#5d7f8c") + rect(x + 2, FLOOR - 3, 1, 1, "#7fa3ad")
        parts.append(f"<g><title>Week of {date}: {count} contributions</title>{art}</g>")
    for _ in range(14):
        parts.append(rect(rng.randrange(8, WIDTH - 8), FLOOR - 4, 1, 1, "#d6fff5",
                          f'class="bubble" style="animation-delay:-{rng.random() * 9:.1f}s"'))
    parts += [fish(26, 34, 8, "#ff9d57", "#fff0dc"), fish(34, 41, 25, "#ffd27a", "#e08a4a"),
              fish(20, 47, 30, "#8fb8ff", "#5a7fd6", True), fish(44, 38, 12, "#ff8f9c", "#c9556f", True)]
    label = f"{total:,} contributions in the last year" if weeks else "The reef is growing"
    parts.append(f'<text x="{WIDTH / 2:g}" y="12" text-anchor="middle" font-size="6.5" font-weight="700" '
                 f'font-family="ui-monospace,Consolas,Menlo,monospace" fill="#eafffa">{label}</text>')
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {HEIGHT}" width="1280" height="400" role="img" aria-label="Pixel art coral reef. Each coral is one week. {label}." shape-rendering="crispEdges">
<style>.ray{{opacity:.06;animation:ray 5s ease-in-out infinite alternate}}.bubble{{animation:rise 9s linear infinite}}.swim,.swim-left{{animation:swim 40s linear infinite}}.swim-left{{animation-name:swim-left}}@keyframes ray{{to{{opacity:.14}}}}@keyframes rise{{from{{transform:none;opacity:.9}}to{{transform:translateY(-78px);opacity:0}}}}@keyframes swim{{from{{transform:translateX(-12px)}}to{{transform:translateX(330px)}}}}@keyframes swim-left{{from{{transform:translateX(330px)}}to{{transform:translateX(-12px)}}}}@media(prefers-reduced-motion:reduce){{*{{animation:none!important}}.swim,.swim-left{{transform:translateX(150px)}}}}</style>
{"".join(parts)}
</svg>
'''


def main():
    total, weeks = fetch_weeks(os.environ["GH_LOGIN"], os.environ["GH_TOKEN"])
    if not weeks:
        raise RuntimeError("GitHub returned no weeks; keeping the current image.")
    OUT.write_text(draw(total, weeks), encoding="utf-8")
    print(f"Drew {len(weeks)} weeks, {total} contributions.")


if __name__ == "__main__":
    main()

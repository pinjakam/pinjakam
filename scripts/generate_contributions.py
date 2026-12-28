"""Generate light and dark contribution graphs for the profile README."""

from __future__ import annotations

import json
import urllib.request
from datetime import date, datetime
from pathlib import Path

USERNAME = "pinjakam"
API = f"https://github-contributions-api.jogruber.de/v4/{USERNAME}?y=last"
ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"

THEMES = {
    "light": {
        "bg": "#fff8f6",
        "border": "#f0dce1",
        "text": "#8a6b74",
        "muted": "#b3949c",
        "levels": ["#ead4da", "#ddb4bf", "#c992a0", "#b56f82", "#8f5164"],
        "petal": "#f3b4c5",
        "petal_deep": "#de7f96",
        "petal_light": "#fde8ee",
        "center": "#c95672",
    },
    "dark": {
        "bg": "#1c1618",
        "border": "#3a2c31",
        "text": "#e8d0d6",
        "muted": "#b3949c",
        "levels": ["#2a2226", "#5c3d48", "#8a5a68", "#c48b9f", "#e8c5ce"],
        "petal": "#f0b7c6",
        "petal_deep": "#d9899d",
        "petal_light": "#f8d5de",
        "center": "#e8a0b2",
    },
}

CELL = 11
GAP = 3
LEFT = 30
TOP = 28
RIGHT = 20
BOTTOM = 30

PETAL_PATH = (
    "M0,-0.7 C2.15,-2.05 3.15,-5.15 0.95,-6.95 "
    "C0.38,-5.95 0,-5.35 0,-5.35 "
    "C0,-5.35 -0.38,-5.95 -0.95,-6.95 "
    "C-3.15,-5.15 -2.15,-2.05 0,-0.7 Z"
)


def fetch_contributions() -> tuple[int, list[dict]]:
    with urllib.request.urlopen(API, timeout=30) as response:
        payload = json.load(response)
    return int(payload["total"]["lastYear"]), payload["contributions"]


def week_index(day: date, start: date) -> int:
    return (day - start).days // 7


def blossom(cx: float, cy: float, scale: float, rotate: float, theme: dict) -> str:
    petals = []
    for i in range(5):
        petals.append(
            f'<path d="{PETAL_PATH}" fill="{theme["petal"]}" transform="rotate({i * 72})"/>'
        )
        petals.append(
            f'<ellipse cx="0" cy="-3.15" rx="0.85" ry="1.55" fill="{theme["petal_deep"]}" '
            f'opacity="0.28" transform="rotate({i * 72})"/>'
        )
    return (
        f'<g transform="translate({cx:.1f} {cy:.1f}) rotate({rotate:.1f}) scale({scale:.2f})">'
        f'{"".join(petals)}'
        f'<circle r="1.35" fill="{theme["center"]}"/>'
        f'<circle r="0.5" fill="{theme["petal_light"]}"/>'
        f"</g>"
    )


def sakura_corner(height: int, theme: dict) -> str:
    # Match the caption's optical center: 11px text sits on baseline height-12.
    caption_baseline = height - 12
    cy = caption_baseline - 4.8
    return f"""
  <g class="sakura" aria-hidden="true" opacity="0.88">
    {blossom(15, cy, 0.78, 18, theme)}
  </g>"""


def month_labels(days: list[dict], start: date) -> list[tuple[int, str]]:
    labels: list[tuple[int, str]] = []
    seen: set[str] = set()
    for item in days:
        current = datetime.strptime(item["date"], "%Y-%m-%d").date()
        key = current.strftime("%Y-%m")
        if current.day <= 7 and key not in seen:
            labels.append((week_index(current, start), current.strftime("%b")))
            seen.add(key)
    return labels


def render_svg(theme_name: str, total: int, days: list[dict]) -> str:
    theme = THEMES[theme_name]
    start = datetime.strptime(days[0]["date"], "%Y-%m-%d").date()
    weeks = week_index(datetime.strptime(days[-1]["date"], "%Y-%m-%d").date(), start) + 1
    width = LEFT + weeks * (CELL + GAP) + RIGHT
    height = TOP + 7 * (CELL + GAP) + BOTTOM

    cells: list[str] = []
    for item in days:
        current = datetime.strptime(item["date"], "%Y-%m-%d").date()
        weekday = (current.weekday() + 1) % 7  # Sunday = 0, matching GitHub
        x = LEFT + week_index(current, start) * (CELL + GAP)
        y = TOP + weekday * (CELL + GAP)
        fill = theme["levels"][int(item["level"])]
        count = int(item["count"])
        noun = "contribution" if count == 1 else "contributions"
        cells.append(
            f'<rect x="{x}" y="{y}" width="{CELL}" height="{CELL}" rx="2.5" fill="{fill}">'
            f"<title>{count} {noun} on {item['date']}</title></rect>"
        )

    months = []
    for week, label in month_labels(days, start):
        x = LEFT + week * (CELL + GAP)
        months.append(
            f'<text x="{x}" y="16" fill="{theme["muted"]}" font-size="10" '
            f'font-family="Segoe UI, Helvetica, Arial, sans-serif">{label}</text>'
        )

    caption = f"{total} contributions in the last year"
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="{caption}">
  <defs>
    <clipPath id="card">
      <rect width="{width}" height="{height}" rx="14"/>
    </clipPath>
  </defs>
  <rect width="{width}" height="{height}" rx="14" fill="{theme["bg"]}" stroke="{theme["border"]}"/>
  <g clip-path="url(#card)">
  {''.join(months)}
  {''.join(cells)}
  {sakura_corner(height, theme)}
  <text x="{LEFT}" y="{height - 12}" fill="{theme["text"]}" font-size="11" font-family="Segoe UI, Helvetica, Arial, sans-serif">{caption}</text>
  </g>
</svg>
"""


def main() -> None:
    total, days = fetch_contributions()
    ASSETS.mkdir(exist_ok=True)
    for theme_name in THEMES:
        path = ASSETS / f"contribution-{theme_name}.svg"
        path.write_text(render_svg(theme_name, total, days), encoding="utf-8")
        print(f"wrote {path}")


if __name__ == "__main__":
    main()

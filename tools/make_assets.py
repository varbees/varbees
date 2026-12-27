#!/usr/bin/env python3
"""Draw the charts on this profile from real data. The hero and product art is drawn by hand and stays as it is.

Nothing here is embedded from a third-party server. Badge and stat-card
services rate-limit, go down, change their rendering without telling you, and
see the traffic of everyone who visits. A page that opens by claiming to care
about dependencies should not have ten of them above the fold.

So: plain SVG, written here, committed. GitHub serves it.

    python3 tools/refresh.py     # pull fresh numbers from the GitHub API
    python3 tools/make_assets.py # redraw

Fonts are the viewer's own monospace stack, because GitHub strips <style>
blocks from README SVGs and a subsetted webfont is a lot of binary to carry
for a heading.
"""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets"
DATA = ROOT / "data"

W = 860
MONO = (
    "ui-monospace,SFMono-Regular,'SF Mono','JetBrains Mono',"
    "Menlo,Consolas,'DejaVu Sans Mono',monospace"
)

# The look of antharmaya.com: warm paper, ink, one green.
#
# Both themes are drawn and selected by prefers-color-scheme. A light panel on
# a dark profile is a glaring white rectangle, so shipping one theme means
# choosing which half of readers get the bad version.
#
# RAMP is five steps of that one green, darkest for the busiest day. A heatmap
# needs shades to be readable at a glance; a single colour turns a year into
# undifferentiated texture.
THEMES = {
    "light": dict(
        PAPER="#FAF8F4",
        CARD="#FAF8F4",
        LINE="#DDD6CB",
        DIM="#6B645A",
        INK="#24211C",
        ACCENT="#234C38",
        RAMP=["#D8D2C8", "#A9C4B2", "#74A085", "#457659", "#234C38"],
    ),
    "dark": dict(
        PAPER="#171411",
        CARD="#171411",
        LINE="#332E28",
        DIM="#A79F94",
        INK="#F1EDE6",
        ACCENT="#8CCBA8",
        RAMP=["#3A342D", "#2F5A45", "#4B8A69", "#6FB28C", "#A3DCBC"],
    ),
}
T = THEMES["light"]


def _load(name, fallback):
    try:
        return json.loads((DATA / name).read_text())
    except Exception:
        return fallback


def _tiers(grid):
    """Thresholds taken from the days that actually have contributions.

    A fixed scale either flattens a quiet year into one tier or blows a busy
    one out to solid @. Quantiles adapt to whatever the year was.
    """
    active = sorted(v for col in grid for v in col if v > 0)
    if not active:
        return [1, 2, 3]
    return [active[int(len(active) * f)] for f in (0.3, 0.6, 0.85)]


def calendar_ascii() -> str:
    """A year of daily contributions as characters on a five-step ramp."""
    st = _load("stats.json", {})
    grid = st.get("grid", [])
    months = st.get("months", [])
    if not grid:
        raise SystemExit("no calendar data")

    q = _tiers(grid)
    ramp = T["RAMP"]
    glyph = ["·", ":", "+", "#", "@"]

    def tier(v: int) -> int:
        if v == 0:
            return 0
        if v <= q[0]:
            return 1
        if v <= q[1]:
            return 2
        if v <= q[2]:
            return 3
        return 4

    cw, rh = 14.2, 15.0
    left, top = 62, 78

    rows = []
    for r, label in enumerate(("mon", "", "wed", "", "fri", "", "")):
        y = top + r * rh
        if label:
            rows.append(
                f'<text x="24" y="{y}" font-family="{MONO}" font-size="11" fill="{T["DIM"]}">{label}</text>'
            )
        # One tspan per run of equal intensity rather than per day: 371
        # elements would be a large file for something that never animates.
        spans, run_t, run_n = [], None, 0
        for col in grid:
            t = tier(col[r] if r < len(col) else 0)
            if t == run_t:
                run_n += 1
            else:
                if run_t is not None:
                    spans.append((run_t, run_n))
                run_t, run_n = t, 1
        if run_t is not None:
            spans.append((run_t, run_n))

        inner = "".join(f'<tspan fill="{ramp[t]}">{glyph[t] * n}</tspan>' for t, n in spans)
        rows.append(
            f'<text x="{left}" y="{y}" font-family="{MONO}" font-size="12.5" '
            f'letter-spacing="{cw - 7.6:.1f}" xml:space="preserve">{inner}</text>'
        )

    # Skip a label that would land on the previous one. The first week of the
    # range is usually partial, so month one and month two can be three days
    # apart and render as "juaug".
    placed, keep = -99, []
    for i, name in months:
        if i - placed < 3:
            continue
        placed = i
        keep.append((i, name))
    mlabels = "".join(
        f'<text x="{left + i * cw:.0f}" y="{top - 20}" font-family="{MONO}" font-size="10" fill="{T["DIM"]}">{name}</text>'
        for i, name in keep
    )

    height = top + 7 * rh + 40
    ly = height - 16
    gx = 62
    legend = "".join(
        f'<text x="{gx + i * 15}" y="{ly}" font-family="{MONO}" font-size="12" fill="{ramp[i]}">{glyph[i]}</text>'
        for i in range(5)
    )
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{height}" viewBox="0 0 {W} {height}" role="img" aria-label="A year of daily contributions. {st.get('total', 0)} total across {st.get('active_days', 0)} active days.">
  <rect width="{W}" height="{height}" rx="12" fill="{T['CARD']}" stroke="{T['LINE']}" stroke-width="1"/>
  <text x="24" y="34" font-family="{MONO}" font-size="11" letter-spacing="1.4" fill="{T['DIM']}">THE YEAR</text>
  <text x="{W - 24}" y="34" font-family="{MONO}" font-size="11" fill="{T['DIM']}" text-anchor="end">{st.get('active_days', 0)} of 365 days had a contribution</text>
  <line x1="20" y1="48" x2="{W - 20}" y2="48" stroke="{T['LINE']}" stroke-width="1"/>
  {mlabels}
  {"".join(rows)}
  <text x="24" y="{ly}" font-family="{MONO}" font-size="10.5" fill="{T['DIM']}">less</text>
  {legend}
  <text x="{gx + 5 * 15 + 6}" y="{ly}" font-family="{MONO}" font-size="10.5" fill="{T['DIM']}">more</text>
</svg>
"""


def stats_panel() -> str:
    """Languages by bytes written, and the shape of the year."""
    langs = _load("languages.json", {})
    total_bytes = sum(langs.values()) or 1
    st = _load("stats.json", {})

    body, y = [], 78
    for name, val in list(langs.items())[:6]:
        pct = 100 * val / total_bytes
        body.append(
            f'<text x="24" y="{y}" font-family="{MONO}" font-size="12" fill="{T["DIM"]}">{name.lower()}</text>'
            f'<rect x="150" y="{y - 9}" width="{int(pct / 100 * 300)}" height="8" fill="{T["ACCENT"]}" opacity="0.9" rx="1"/>'
            f'<text x="470" y="{y}" font-family="{MONO}" font-size="12" fill="{T["DIM"]}" text-anchor="end">{pct:.0f}%</text>'
        )
        y += 24

    ry = 78
    for label, val in (
        ("current streak", f"{st.get('current_streak', 0)} days"),
        ("longest streak", f"{st.get('longest_streak', 0)} days"),
        ("active days", f"{st.get('active_days', 0)} / 365"),
        ("public repos", str(st.get("public_repos", 0))),
    ):
        body.append(
            f'<text x="530" y="{ry}" font-family="{MONO}" font-size="12" fill="{T["DIM"]}">{label}</text>'
            f'<text x="{W - 24}" y="{ry}" font-family="{MONO}" font-size="12" font-weight="700" fill="{T["INK"]}" text-anchor="end">{val}</text>'
        )
        ry += 24

    height = max(y, ry) + 16
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{height}" viewBox="0 0 {W} {height}" role="img" aria-label="Languages by bytes written">
  <rect width="{W}" height="{height}" rx="12" fill="{T['CARD']}" stroke="{T['LINE']}" stroke-width="1"/>
  <text x="24" y="34" font-family="{MONO}" font-size="11" letter-spacing="1.4" fill="{T['DIM']}">BY BYTES WRITTEN</text>
  <text x="530" y="34" font-family="{MONO}" font-size="11" letter-spacing="1.4" fill="{T['DIM']}">THE YEAR</text>
  <line x1="20" y1="48" x2="{W - 20}" y2="48" stroke="{T['LINE']}" stroke-width="1"/>
  {"".join(body)}
</svg>
"""


def main() -> None:
    global T
    OUT.mkdir(parents=True, exist_ok=True)
    for theme, palette in THEMES.items():
        T = palette
        sfx = f"-{theme}"
        (OUT / f"stats{sfx}.svg").write_text(stats_panel())
        (OUT / f"calendar{sfx}.svg").write_text(calendar_ascii())
    print(f"wrote {len(list(OUT.glob('*.svg')))} svg files (light + dark)")


if __name__ == "__main__":
    main()

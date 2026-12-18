"""Generate GitHub-native light and dark language breakdown SVGs.

Uses only the standard library. Reads GITHUB_TOKEN (or PROFILE_TOKEN for
private repos). Only language names and percentages are written, never repo names.
"""
import json
import os
import sys
import urllib.request
from collections import Counter

USER = os.environ.get("PROFILE_USER", "Davemaina1")
TOKEN = os.environ.get("PROFILE_TOKEN") or os.environ.get("GITHUB_TOKEN", "")
OUT_DIR = os.environ.get("OUT_DIR", "assets")
TOP_N = 6

LANG_COLORS = {
    "Python": "#3572A5",
    "TypeScript": "#3178C6",
    "JavaScript": "#f1e05a",
    "HTML": "#e34c26",
    "CSS": "#563d7c",
    "Go": "#00ADD8",
    "Rust": "#dea584",
    "Shell": "#89e051",
    "Jupyter Notebook": "#DA5B0B",
    "Dockerfile": "#384d54",
    "SQL": "#e38c00",
}
FALLBACK_COLORS = ["#6e7781", "#8250df", "#1a7f37", "#bf8700", "#cf222e", "#0969da"]

THEMES = {
    "light": {
        "bg": "#ffffff",
        "border": "#d0d7de",
        "text": "#1f2328",
        "muted": "#656d76",
        "track": "#eaeef2",
    },
    "dark": {
        "bg": "#0d1117",
        "border": "#30363d",
        "text": "#e6edf3",
        "muted": "#8b949e",
        "track": "#21262d",
    },
}


def fetch_repos():
    repos, page = [], 1
    while True:
        if os.environ.get("PROFILE_TOKEN"):  # personal token: includes private repos
            url = f"https://api.github.com/user/repos?per_page=100&page={page}&affiliation=owner"
        else:  # Actions token has no user identity: public repos only
            url = f"https://api.github.com/users/{USER}/repos?per_page=100&page={page}&type=owner"
        req = urllib.request.Request(
            url,
            headers={
                "Authorization": f"Bearer {TOKEN}",
                "Accept": "application/vnd.github+json",
            },
        )
        with urllib.request.urlopen(req, timeout=30) as resp:
            batch = json.load(resp)
        repos += batch
        if len(batch) < 100:
            return repos
        page += 1


def color_for(lang, idx):
    return LANG_COLORS.get(lang, FALLBACK_COLORS[idx % len(FALLBACK_COLORS)])


def render(counts, theme_name):
    t = THEMES[theme_name]
    items = counts.most_common(TOP_N)
    total = sum(n for _, n in items)
    width = 540
    bar_x, bar_y, bar_w, bar_h = 20, 44, width - 40, 8

    segments = []
    cursor = float(bar_x)
    gap = 2.0
    usable_w = bar_w - gap * max(0, len(items) - 1)
    for idx, (lang, n) in enumerate(items):
        seg_w = usable_w * (n / total)
        segments.append(
            f'<rect x="{cursor:.2f}" y="{bar_y}" width="{seg_w:.2f}" height="{bar_h}" '
            f'fill="{color_for(lang, idx)}"/>'
        )
        cursor += seg_w + gap

    legend = []
    cols = 3
    col_w = (width - 40) / cols
    for idx, (lang, n) in enumerate(items):
        row, col = divmod(idx, cols)
        x = 20 + col * col_w
        y = 76 + row * 24
        pct = 100 * n / total
        c = color_for(lang, idx)
        legend.append(
            f'<circle cx="{x + 4:.1f}" cy="{y - 4:.1f}" r="4" fill="{c}"/>'
            f'<text x="{x + 14:.1f}" y="{y}" class="l">{lang} '
            f'<tspan class="m">{pct:.0f}%</tspan></text>'
        )

    rows = (len(items) + cols - 1) // cols
    height = 70 + rows * 24 + 8
    clip_id = f"bar-clip-{theme_name}"

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}">'
        f"<style>"
        f'.h{{font:600 13px -apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif;fill:{t["text"]}}}'
        f'.s{{font:400 11px -apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif;fill:{t["muted"]}}}'
        f'.l{{font:600 12px -apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif;fill:{t["text"]}}}'
        f'.m{{font-weight:400;fill:{t["muted"]}}}'
        f"</style>"
        f'<defs><clipPath id="{clip_id}">'
        f'<rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" rx="4"/>'
        f"</clipPath></defs>"
        f'<rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" rx="6" '
        f'fill="{t["bg"]}" stroke="{t["border"]}"/>'
        f'<text x="20" y="28" class="h">Languages</text>'
        f'<text x="{width - 20}" y="28" class="s" text-anchor="end">Own repositories</text>'
        f'<rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" rx="4" fill="{t["track"]}"/>'
        f'<g clip-path="url(#{clip_id})">{"".join(segments)}</g>'
        f'{"".join(legend)}'
        f"</svg>"
    )


def main():
    if not TOKEN:
        sys.exit("GITHUB_TOKEN is not set")
    repos = [
        r
        for r in fetch_repos()
        if r.get("language") and not r.get("archived") and not r.get("fork")
    ]
    if not repos:
        sys.exit("no repositories with a detected language")
    counts = Counter(r["language"] for r in repos)
    os.makedirs(OUT_DIR, exist_ok=True)
    for theme in ("light", "dark"):
        path = os.path.join(OUT_DIR, f"top-langs-{theme}.svg")
        with open(path, "w", encoding="utf-8") as f:
            f.write(render(counts, theme))
        print(f"wrote {path}: {dict(counts.most_common(TOP_N))}")


if __name__ == "__main__":
    main()

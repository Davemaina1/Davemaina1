"""Generate assets/top-langs.svg: share of repos by primary language.

Uses only the standard library. Reads GITHUB_TOKEN (or PROFILE_TOKEN for
private repos). Only language names and counts are written, never repo names.
"""
import json
import os
import sys
import urllib.request
from collections import Counter

USER = os.environ.get("PROFILE_USER", "Davemaina1")
TOKEN = os.environ.get("PROFILE_TOKEN") or os.environ.get("GITHUB_TOKEN", "")
OUT = os.environ.get("OUT", "assets/top-langs.svg")
TOP_N = 6
COLORS = ["#bd93f9", "#ff79c6", "#8be9fd", "#50fa7b", "#ffb86c", "#f1fa8c"]


def fetch_repos():
    repos, page = [], 1
    while True:
        if os.environ.get("PROFILE_TOKEN"):  # personal token: includes private repos
            url = f"https://api.github.com/user/repos?per_page=100&page={page}&affiliation=owner"
        else:  # Actions token has no user identity: public repos only
            url = f"https://api.github.com/users/{USER}/repos?per_page=100&page={page}&type=owner"
        req = urllib.request.Request(url, headers={
            "Authorization": f"Bearer {TOKEN}",
            "Accept": "application/vnd.github+json",
        })
        with urllib.request.urlopen(req, timeout=30) as resp:
            batch = json.load(resp)
        repos += batch
        if len(batch) < 100:
            return repos
        page += 1


def render(counts):
    total = sum(counts.values())
    rows = []
    for i, (lang, n) in enumerate(counts.most_common(TOP_N)):
        pct = 100 * n / total
        y = 62 + i * 30
        color = COLORS[i % len(COLORS)]
        rows.append(
            f'<text x="20" y="{y}" class="t">{lang}</text>'
            f'<text x="320" y="{y}" class="t" text-anchor="end">{pct:.0f}%</text>'
            f'<rect x="20" y="{y + 6}" width="300" height="6" rx="3" fill="#44475a"/>'
            f'<rect x="20" y="{y + 6}" width="{3 * pct:.1f}" height="6" rx="3" fill="{color}"/>'
        )
    height = 62 + TOP_N * 30
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="340" height="{height}" '
        f'viewBox="0 0 340 {height}"><style>.t{{font:13px "Segoe UI",Ubuntu,sans-serif;fill:#f8f8f2}}'
        f'.h{{font:600 16px "Segoe UI",Ubuntu,sans-serif;fill:#bd93f9}}</style>'
        f'<rect width="340" height="{height}" rx="8" fill="#282a36"/>'
        f'<text x="20" y="32" class="h">Top Languages (own repos)</text>' + "".join(rows) + "</svg>"
    )


def main():
    if not TOKEN:
        sys.exit("GITHUB_TOKEN is not set")
    repos = [r for r in fetch_repos() if r.get("language") and not r.get("archived") and not r.get("fork")]
    if not repos:
        sys.exit("no repositories with a detected language")
    counts = Counter(r["language"] for r in repos)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(render(counts))
    print(f"wrote {OUT}: {dict(counts.most_common(TOP_N))}")


if __name__ == "__main__":
    main()

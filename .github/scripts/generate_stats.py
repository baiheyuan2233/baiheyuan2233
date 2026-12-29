import html
import json
import os
import urllib.request
from datetime import datetime, timezone

OWNER = os.environ.get("GITHUB_REPOSITORY_OWNER", "baiheyuan2233")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
OUTPUT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "assets")

MONO_RAMP = [
    "#EAE4D9",
    "#C4A56A",
    "#9E988E",
    "#78736B",
    "#57544E",
    "#3B3935",
]


def gh_get(url: str):
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": f"{OWNER}-profile-stats",
    }
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_public_stats():
    user = gh_get(f"https://api.github.com/users/{OWNER}")
    repos = gh_get(f"https://api.github.com/users/{OWNER}/repos?type=owner&per_page=100")

    pub_repos = [r for r in repos if not r.get("fork") and not r.get("private") and r.get("name") != OWNER]
    stars = sum(r.get("stargazers_count", 0) for r in pub_repos)
    forks = sum(r.get("forks_count", 0) for r in pub_repos)

    lang_bytes = {}
    for repo in pub_repos:
        langs = gh_get(repo["languages_url"])
        for name, size in langs.items():
            lang_bytes[name] = lang_bytes.get(name, 0) + size

    total_bytes = sum(lang_bytes.values()) or 1
    top_langs = sorted(lang_bytes.items(), key=lambda item: item[1], reverse=True)[:6]
    lang_rows = [
        {
            "name": name,
            "pct": round(size * 100.0 / total_bytes, 1),
            "color": MONO_RAMP[idx % len(MONO_RAMP)],
        }
        for idx, (name, size) in enumerate(top_langs)
    ]

    return {
        "login": user.get("login", OWNER),
        "display_name": user.get("name") or user.get("login", OWNER),
        "followers": user.get("followers", 0),
        "following": user.get("following", 0),
        "public_repos": len(pub_repos),
        "stars": stars,
        "forks": forks,
        "languages": lang_rows,
        "updated": datetime.now(timezone.utc).strftime("%Y-%m-%d UTC"),
    }


def render_stats_svg(stats: dict) -> str:
    display = html.escape(stats.get("display_name") or stats["login"])
    updated = html.escape(stats["updated"])
    rows = [
        ("Public Repositories", str(stats["public_repos"]), "#C4A56A"),
        ("Total Stars", str(stats["stars"]), "#EAE4D9"),
        ("Total Forks", str(stats["forks"]), "#9E988E"),
        ("Followers", str(stats["followers"]), "#78736B"),
    ]
    items_svg = []
    for idx, (label, value, accent) in enumerate(rows):
        y = 76 + idx * 27
        items_svg.append(
            f'<rect x="26" y="{y - 8}" width="6" height="6" rx="1" fill="{accent}"/>'
            f'<text x="42" y="{y}" fill="#B8B2A7" font-size="13" font-family="Segoe UI, Helvetica, Arial, sans-serif">{html.escape(label)}</text>'
            f'<text x="469" y="{y}" text-anchor="end" fill="#EAE4D9" font-size="13.5" font-weight="600" font-family="Consolas, Courier New, monospace">{html.escape(value)}</text>'
        )

    return f"""<svg width="495" height="196" viewBox="0 0 495 196" fill="none" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="{display} Overview">
  <rect x="0.5" y="0.5" width="494" height="195" rx="8" fill="#0C0D10" stroke="#25272E"/>
  <text x="26" y="36" fill="#EAE4D9" font-size="16" font-weight="400" font-family="Georgia, Times New Roman, serif" letter-spacing="0.6">{display} · Overview</text>
  <line x1="26" y1="50" x2="469" y2="50" stroke="#22242B" stroke-width="1"/>
  {''.join(items_svg)}
  <text x="469" y="182" text-anchor="end" fill="#6E6A63" font-size="10" font-family="Consolas, Courier New, monospace">UPDATED {updated}</text>
</svg>
"""


def render_languages_svg(stats: dict) -> str:
    langs = stats["languages"]
    bar_width = 443.0
    x_cursor = 26.0
    bar_segments = []
    for idx, item in enumerate(langs):
        seg_w = max(4.0, bar_width * (item["pct"] / 100.0))
        color = MONO_RAMP[idx % len(MONO_RAMP)]
        bar_segments.append(
            f'<rect x="{x_cursor:.1f}" y="60" width="{seg_w:.1f}" height="8" fill="{color}"/>'
        )
        x_cursor += seg_w

    legend_svg = []
    for idx, item in enumerate(langs):
        col = idx % 2
        row = idx // 2
        lx = 26 + col * 228
        ly = 100 + row * 28
        color = MONO_RAMP[idx % len(MONO_RAMP)]
        legend_svg.append(
            f'<rect x="{lx}" y="{ly - 8}" width="7" height="7" rx="1" fill="{color}"/>'
            f'<text x="{lx + 16}" y="{ly}" fill="#B8B2A7" font-size="12.5" font-family="Segoe UI, Helvetica, Arial, sans-serif">{html.escape(item["name"])}</text>'
            f'<text x="{lx + 205}" y="{ly}" text-anchor="end" fill="#8A857C" font-size="12" font-family="Consolas, Courier New, monospace">{item["pct"]}%</text>'
        )

    return f"""<svg width="495" height="196" viewBox="0 0 495 196" fill="none" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Language Distribution">
  <defs>
    <clipPath id="lang-bar-clip">
      <rect x="26" y="60" width="443" height="8" rx="3"/>
    </clipPath>
  </defs>
  <rect x="0.5" y="0.5" width="494" height="195" rx="8" fill="#0C0D10" stroke="#25272E"/>
  <text x="26" y="36" fill="#EAE4D9" font-size="16" font-weight="400" font-family="Georgia, Times New Roman, serif" letter-spacing="0.6">Language Distribution</text>
  <line x1="26" y1="48" x2="469" y2="48" stroke="#22242B" stroke-width="1"/>
  <rect x="26" y="60" width="443" height="8" rx="3" fill="#1A1C22"/>
  <g clip-path="url(#lang-bar-clip)">
    {''.join(bar_segments)}
  </g>
  {''.join(legend_svg)}
</svg>
"""


def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    stats_json = os.environ.get("STATS_JSON_PATH", "")
    if stats_json and os.path.exists(stats_json):
        with open(stats_json, "r", encoding="utf-8") as f:
            stats = json.load(f)
    else:
        stats = fetch_public_stats()
    with open(os.path.join(OUTPUT_DIR, "profile-stats.svg"), "w", encoding="utf-8", newline="\n") as f:
        f.write(render_stats_svg(stats))
    with open(os.path.join(OUTPUT_DIR, "top-languages.svg"), "w", encoding="utf-8", newline="\n") as f:
        f.write(render_languages_svg(stats))
    print(f"Generated profile SVGs for {stats['login']} ({len(stats['languages'])} languages)")


if __name__ == "__main__":
    main()

import html
import json
import os
import urllib.request
from datetime import datetime, timezone

OWNER = os.environ.get("GITHUB_REPOSITORY_OWNER", "baiheyuan2233")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
OUTPUT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "assets")

LANG_COLORS = {
    "JavaScript": "#f1e05a",
    "TypeScript": "#3178c6",
    "Python": "#3572A5",
    "Java": "#b07219",
    "C#": "#178600",
    "HTML": "#e34c26",
    "CSS": "#563d7c",
    "PowerShell": "#012456",
    "Shell": "#89e051",
    "Go": "#00ADD8",
    "Rust": "#dea584",
}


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

    stars = sum(r.get("stargazers_count", 0) for r in repos if not r.get("fork"))
    forks = sum(r.get("forks_count", 0) for r in repos if not r.get("fork"))
    public_repos = sum(1 for r in repos if not r.get("fork") and r.get("name") != OWNER)

    lang_bytes = {}
    for repo in repos:
        if repo.get("fork") or repo.get("name") == OWNER:
            continue
        langs = gh_get(repo["languages_url"])
        for name, size in langs.items():
            lang_bytes[name] = lang_bytes.get(name, 0) + size

    total_bytes = sum(lang_bytes.values()) or 1
    top_langs = sorted(lang_bytes.items(), key=lambda item: item[1], reverse=True)[:6]
    lang_rows = [
        {
            "name": name,
            "pct": round(size * 100.0 / total_bytes, 1),
            "color": LANG_COLORS.get(name, "#8b949e"),
        }
        for name, size in top_langs
    ]

    return {
        "login": user.get("login", OWNER),
        "display_name": user.get("name") or user.get("login", OWNER),
        "followers": user.get("followers", 0),
        "following": user.get("following", 0),
        "public_repos": public_repos,
        "stars": stars,
        "forks": forks,
        "languages": lang_rows,
        "updated": datetime.now(timezone.utc).strftime("%Y-%m-%d UTC"),
    }


def render_stats_svg(stats: dict) -> str:
    login = html.escape(stats.get("display_name") or stats["login"])
    updated = html.escape(stats["updated"])
    rows = [
        ("Public Projects", str(stats["public_repos"]), "#58a6ff"),
        ("Total Stars", str(stats["stars"]), "#e3b341"),
        ("Total Forks", str(stats["forks"]), "#3fb950"),
        ("Followers", str(stats["followers"]), "#a371f7"),
    ]
    items_svg = []
    for idx, (label, value, accent) in enumerate(rows):
        y = 74 + idx * 27
        items_svg.append(
            f'<circle cx="30" cy="{y - 5}" r="4.5" fill="{accent}"/>'
            f'<text x="44" y="{y}" fill="#c9d1d9" font-size="13.5" font-family="Segoe UI, Ubuntu, sans-serif">{html.escape(label)}</text>'
            f'<text x="465" y="{y}" text-anchor="end" fill="#f0f6fc" font-size="14" font-weight="600" font-family="Segoe UI, Ubuntu, sans-serif">{html.escape(value)}</text>'
        )

    return f"""<svg width="495" height="195" viewBox="0 0 495 195" fill="none" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="{login} GitHub Stats">
  <rect x="0.5" y="0.5" width="494" height="194" rx="10" fill="#0d1117" stroke="#30363d"/>
  <text x="26" y="36" fill="#58a6ff" font-size="17" font-weight="700" font-family="Segoe UI, Ubuntu, sans-serif">{login}&apos;s GitHub Overview</text>
  <line x1="26" y1="50" x2="469" y2="50" stroke="#21262d" stroke-width="1"/>
  {''.join(items_svg)}
  <text x="469" y="182" text-anchor="end" fill="#8b949e" font-size="10.5" font-family="Segoe UI, Ubuntu, sans-serif">Auto-updated {updated}</text>
</svg>
"""


def render_languages_svg(stats: dict) -> str:
    langs = stats["languages"]
    bar_width = 443.0
    x_cursor = 26.0
    bar_segments = []
    for item in langs:
        seg_w = max(4.0, bar_width * (item["pct"] / 100.0))
        bar_segments.append(
            f'<rect x="{x_cursor:.1f}" y="58" width="{seg_w:.1f}" height="10" fill="{item["color"]}"/>'
        )
        x_cursor += seg_w

    legend_svg = []
    for idx, item in enumerate(langs):
        col = idx % 2
        row = idx // 2
        lx = 26 + col * 228
        ly = 98 + row * 28
        legend_svg.append(
            f'<circle cx="{lx + 5}" cy="{ly - 4}" r="5" fill="{item["color"]}"/>'
            f'<text x="{lx + 18}" y="{ly}" fill="#c9d1d9" font-size="13" font-family="Segoe UI, Ubuntu, sans-serif">{html.escape(item["name"])}</text>'
            f'<text x="{lx + 205}" y="{ly}" text-anchor="end" fill="#8b949e" font-size="12.5" font-family="Segoe UI, Ubuntu, sans-serif">{item["pct"]}%</text>'
        )

    return f"""<svg width="495" height="195" viewBox="0 0 495 195" fill="none" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Most Used Languages">
  <defs>
    <clipPath id="lang-bar-clip">
      <rect x="26" y="58" width="443" height="10" rx="5"/>
    </clipPath>
  </defs>
  <rect x="0.5" y="0.5" width="494" height="194" rx="10" fill="#0d1117" stroke="#30363d"/>
  <text x="26" y="36" fill="#58a6ff" font-size="17" font-weight="700" font-family="Segoe UI, Ubuntu, sans-serif">Top Languages (Public Repos)</text>
  <rect x="26" y="58" width="443" height="10" rx="5" fill="#21262d"/>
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

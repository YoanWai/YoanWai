"""Refresh the release list and star counts in README.md from the GitHub API."""

import json
import os
import re
import sys
import urllib.request
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

RELEASE_REPOS = ["wainmann/agent-manager", "YoanWai/runrack", "YoanWai/stremio-mcp"]
README = Path(__file__).resolve().parent.parent / "README.md"
STARS = re.compile(r"(<!-- stars:([\w.-]+/[\w.-]+) -->).*?(<!-- /stars -->)")
RELEASES = re.compile(r"(<!-- releases:start -->\n).*?(<!-- releases:end -->)", re.DOTALL)


def fetch(path):
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "profile-readme"}
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    request = urllib.request.Request(f"https://api.github.com/{path}", headers=headers)
    with urllib.request.urlopen(request, timeout=20) as response:
        return json.load(response)


def rounded(stars):
    if stars < 100:
        return str(stars)
    if stars < 1000:
        nearest = round(stars / 50) * 50
        return f"~{nearest}" if nearest < 1000 else "~1K"
    if stars < 10000:
        return f"~{round(stars / 500) / 2:g}K"
    return f"~{round(stars / 1000)}K"


def release_line(repo, release):
    published = datetime.fromisoformat(release["published_at"]).astimezone(ZoneInfo("Asia/Jerusalem"))
    name = repo.split("/")[1]
    date = f"{published.day} {published:%b %Y}"
    return f"- [{name} {release['tag_name']}]({release['html_url']}) · {date}\n"


def replace_required(pattern, replacement, text):
    updated, count = pattern.subn(replacement, text)
    if not count:
        sys.exit(f"README marker missing: {pattern.pattern}")
    return updated


def main():
    releases = [(repo, fetch(f"repos/{repo}/releases/latest")) for repo in RELEASE_REPOS]
    releases.sort(key=lambda item: item[1]["published_at"], reverse=True)
    lines = "".join(release_line(repo, release) for repo, release in releases)

    text = README.read_text(encoding="utf-8")
    text = replace_required(RELEASES, lambda match: match[1] + lines + match[2], text)
    text = replace_required(
        STARS,
        lambda match: match[1] + rounded(fetch(f"repos/{match[2]}")["stargazers_count"]) + match[3],
        text,
    )
    README.write_text(text, encoding="utf-8")


if __name__ == "__main__":
    main()

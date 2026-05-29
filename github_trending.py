#!/usr/bin/env python3
import argparse
import html
import re
import sys
from dataclasses import dataclass
from datetime import datetime
from typing import List
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


TRENDING_URL = "https://github.com/trending"


@dataclass
class Repository:
    rank: int
    name: str
    url: str
    description: str
    language: str
    stars: str
    stars_today: str


def clean_text(value: str) -> str:
    value = re.sub(r"<[^>]+>", " ", value)
    value = html.unescape(value)
    return re.sub(r"\s+", " ", value).strip()


def first_match(pattern: str, text: str, default: str = "") -> str:
    match = re.search(pattern, text, re.DOTALL | re.IGNORECASE)
    return clean_text(match.group(1)) if match else default


def fetch_trending(since: str) -> str:
    url = f"{TRENDING_URL}?since={since}"
    request = Request(
        url,
        headers={
            "User-Agent": "ghTrending/1.0",
            "Accept": "text/html,application/xhtml+xml",
        },
    )
    with urlopen(request, timeout=20) as response:
        return response.read().decode("utf-8", errors="replace")


def parse_repositories(page: str, limit: int) -> List[Repository]:
    articles = re.findall(
        r'<article class="Box-row">.*?</article>',
        page,
        flags=re.DOTALL | re.IGNORECASE,
    )
    repositories: List[Repository] = []

    for article in articles[:limit]:
        path = first_match(r'<h2[^>]*>.*?<a[^>]+href="([^"]+)"', article)
        if not path:
            continue

        name = path.strip("/")
        description = first_match(r'<p[^>]*class="[^"]*col-9[^"]*"[^>]*>(.*?)</p>', article, "-")
        language = first_match(r'<span itemprop="programmingLanguage">([^<]+)</span>', article, "-")

        star_matches = re.findall(
            r'<a[^>]+href="/[^"]+/stargazers"[^>]*>(.*?)</a>',
            article,
            flags=re.DOTALL | re.IGNORECASE,
        )
        stars = clean_text(star_matches[0]) if star_matches else "-"

        stars_today = first_match(
            r'<span[^>]*class="[^"]*float-sm-right[^"]*"[^>]*>(.*?)</span>',
            article,
            "-",
        )

        repositories.append(
            Repository(
                rank=len(repositories) + 1,
                name=name,
                url=f"https://github.com/{name}",
                description=description,
                language=language,
                stars=stars,
                stars_today=stars_today,
            )
        )

    return repositories


def print_repositories(repositories: List[Repository], since: str) -> None:
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"GitHub Trending Top {len(repositories)} ({since})")
    print(f"Fetched at: {now}")
    print()

    for repo in repositories:
        print(f"{repo.rank}. {repo.name}")
        print(f"   URL: {repo.url}")
        print(f"   Description: {repo.description}")
        print(f"   Language: {repo.language}")
        print(f"   Stars: {repo.stars}")
        print(f"   Today: {repo.stars_today}")
        print()


def main() -> int:
    parser = argparse.ArgumentParser(description="Show GitHub Trending repositories.")
    parser.add_argument(
        "--since",
        choices=("daily", "weekly", "monthly"),
        default="daily",
        help="Trending period to fetch.",
    )
    parser.add_argument("--limit", type=int, default=10, help="Number of repositories to show.")
    args = parser.parse_args()

    try:
        page = fetch_trending(args.since)
        repositories = parse_repositories(page, args.limit)
    except (HTTPError, URLError, TimeoutError) as exc:
        print(f"Failed to fetch GitHub Trending: {exc}", file=sys.stderr)
        return 1

    if not repositories:
        print("No repositories found. GitHub page structure may have changed.", file=sys.stderr)
        return 1

    print_repositories(repositories, args.since)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Refresh stats.svg with Python 3.9+ using only public GitHub repository data."""

import json
import os
import time
from math import tau
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

OWNER = "JustZiyu"
OUTPUT = Path(__file__).resolve().parents[1] / "stats.svg"


def github_search(params):
    headers = {"Accept": "application/vnd.github+json", "User-Agent": f"{OWNER}-profile"}
    if token := os.environ.get("PROFILE_STATS_TOKEN"):
        headers["Authorization"] = f"Bearer {token}"
    request = Request("https://api.github.com/search/repositories?" + params, headers=headers)
    for attempt in range(2):
        try:
            with urlopen(request, timeout=20) as response:
                return json.load(response)
        except HTTPError as error:
            delay = int(error.headers.get("X-RateLimit-Reset", 0)) - int(time.time()) + 8
            if attempt or error.code not in (403, 429) or not 1 <= delay <= 70:
                raise
            time.sleep(delay)


def public_repos():
    """Fetch all public repositories, including forks."""
    repos = {}
    for page in range(1, 11):
        params = urlencode({
            "q": f"user:{OWNER} is:public fork:true",
            "per_page": 100,
            "page": page,
        })
        data = github_search(params)
        if data["incomplete_results"] or data["total_count"] > 1000:
            raise RuntimeError("The search was incomplete. Keeping the last successful card.")
        for repo in data["items"]:
            if repo["private"] or repo["owner"]["login"].lower() != OWNER.lower():
                raise RuntimeError("Unexpected repository returned by GitHub.")
            repos[repo["id"]] = repo
        if len(repos) == data["total_count"] and repos:
            return list(repos.values())
        if not data["items"]:
            break
    raise RuntimeError("The repository list could not be verified.")


def render(repos):
    originals = [repo for repo in repos if not repo["fork"]]
    total = len(repos)
    forks = total - len(originals)
    stars = sum(repo["stargazers_count"] for repo in originals)
    languages = len({repo["language"] for repo in originals if repo["language"]})
    arc = tau * 58 * len(originals) / total
    star_size = min(45, 154 // len(f"{stars:,}"))
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="840" height="164" viewBox="0 0 840 164" role="img" aria-labelledby="title description">
  <title id="title">Public GitHub stats for {OWNER}</title>
  <desc id="description">{total} public repositories, including {len(originals)} originals and {forks} forks. Non-fork repositories have {languages} distinct primary languages and {stars} stars.</desc>
  <rect width="840" height="164" rx="19" fill="#181432"/>
  <g fill="none" stroke="#413961" stroke-width="2">
    <path d="M368 32V132M633 32V132"/>
  </g>
  <g fill="#fff5df" font-family="Arial, Helvetica, sans-serif">
    <g text-anchor="middle" transform="translate(96 82)">
      <g fill="none" stroke-width="11">
        <circle r="58" stroke="#ff8a43"/>
        <circle r="58" stroke="#86edd3" stroke-dasharray="{arc:.4f} 365" transform="rotate(-90)"/>
      </g>
      <text y="6" font-size="46" font-weight="bold">{total}</text>
      <text y="30" font-size="19" fill="#e1dcf8">Repos</text>
    </g>
    <g font-size="21" fill="#e1dcf8">
      <circle cx="191" cy="58" r="7" fill="#86edd3"/>
      <circle cx="191" cy="107" r="7" fill="#ff8a43"/>
      <text x="209" y="65">Originals</text>
      <text x="209" y="114">Forks</text>
    </g>
    <g font-weight="bold" font-size="27" text-anchor="end">
      <text x="337" y="67">{len(originals)}</text>
      <text x="337" y="116">{forks}</text>
    </g>
    <g font-size="45" font-weight="bold" text-anchor="middle">
      <text x="530" y="82">{languages}</text>
      <text x="766" y="{66 + star_size // 3}" font-size="{star_size}">{stars:,}</text>
    </g>
    <g font-size="21" text-anchor="middle" fill="#e1dcf8">
      <text x="500" y="121">Primary languages</text>
      <text x="734" y="121">Stars</text>
    </g>
    <path d="M457 54L445 65L457 76M486 54L498 65L486 76M477 48L466 82" stroke="#b9acff" fill="none" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>
    <path transform="translate(-10)" d="M702 44L709 58L725 60L713 71L716 86L702 79L688 86L690 71L679 60L695 58Z" stroke="#ffde82" fill="#ffde82" stroke-width="3" stroke-linejoin="round"/>
  </g>
</svg>
"""


if __name__ == "__main__":
    OUTPUT.write_bytes(render(public_repos()).encode("utf-8"))

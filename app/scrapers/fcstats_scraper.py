from __future__ import annotations

from typing import Any

import requests
from bs4 import BeautifulSoup

FCSTATS_TODAY_URL = "https://fcstats.com/todays-matches.php"
FCSTATS_TOMORROW_URL = "https://fcstats.com/tomorrows-matches.php"


class FCStatsScraperError(RuntimeError):
    """Raised when FCStats data cannot be fetched or parsed."""


def scrape_fcstats_matches(target_url: str = FCSTATS_TODAY_URL, timeout_seconds: int = 12) -> list[dict[str, Any]]:
    """Scrape today's matches from FCStats.

    Returns a list of dictionaries:
    {
        "home": str,
        "time_or_score": str,
        "away": str,
    }
    """
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0.0.0 Safari/537.36"
        )
    }

    try:
        response = requests.get(target_url, headers=headers, timeout=timeout_seconds)
        response.raise_for_status()
    except requests.RequestException as exc:
        raise FCStatsScraperError(f"Erreur lors de la récupération de FCStats: {exc}") from exc

    soup = BeautifulSoup(response.content, "html.parser")
    match_rows = soup.find_all("tr", class_=lambda css_class: css_class and "matchRow" in css_class)

    matches: list[dict[str, Any]] = []
    for row in match_rows:
        home_td = row.find("td", class_=lambda css_class: css_class and "teamHomeName" in css_class)
        result_td = row.find("td", class_=lambda css_class: css_class and "matchResult" in css_class)
        away_td = row.find("td", class_=lambda css_class: css_class and "teamAwayName" in css_class)

        if not home_td or not away_td:
            continue

        matches.append(
            {
                "home": home_td.get_text(strip=True),
                "time_or_score": result_td.get_text(strip=True) if result_td else "N/A",
                "away": away_td.get_text(strip=True),
            }
        )

    return matches

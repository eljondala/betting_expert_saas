from __future__ import annotations

import os
from datetime import datetime, timedelta

import requests


class ApiFootballError(RuntimeError):
    """Raised when API-Football cannot return fixtures."""


def get_matches(day: str = "today") -> list[dict[str, str]]:
    """Fetch fixtures from the official API-Football v3 endpoint."""
    target_date = datetime.now()
    if day == "tomorrow":
        target_date += timedelta(days=1)

    date_str = target_date.strftime("%Y-%m-%d")
    api_key = os.environ.get("API_FOOTBALL_KEY")
    if not api_key:
        raise ApiFootballError("La variable d'environnement API_FOOTBALL_KEY n'est pas définie.")

    url = "https://v3.football.api-sports.io/fixtures"
    query_params = {
        "date": date_str,
        "status": "NS",
    }
    headers = {
        "x-apisports-key": api_key,
    }

    try:
        response = requests.get(url, headers=headers, params=query_params, timeout=12)
        response.raise_for_status()
        payload = response.json()
    except requests.RequestException as exc:
        raise ApiFootballError(f"Erreur HTTP API-Football: {exc}") from exc
    except ValueError as exc:
        raise ApiFootballError("Réponse JSON invalide de l'API-Football.") from exc

    errors = payload.get("errors")
    if errors:
        raise ApiFootballError(f"Erreur API: {errors}")

    matches: list[dict[str, str]] = []
    for fixture in (payload.get("response") or [])[:25]:
        try:
            fixture_date = fixture["fixture"]["date"]
            match_time = datetime.fromisoformat(fixture_date.replace("Z", "+00:00")).strftime("%H:%M")
            matches.append(
                {
                    "home": fixture["teams"]["home"]["name"],
                    "time_or_score": match_time,
                    "away": fixture["teams"]["away"]["name"],
                    "league": fixture.get("league", {}).get("name", ""),
                }
            )
        except (KeyError, TypeError, ValueError):
            continue

    return matches
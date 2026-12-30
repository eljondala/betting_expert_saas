from __future__ import annotations

from datetime import UTC, datetime, timedelta

import httpx


class OfficialMatchesProviderError(RuntimeError):
    """Raised when the official matches provider cannot return data."""


class ApiSportsFootballProvider:
    """Fetch football fixtures from API-Football (api-sports)."""

    def __init__(
        self,
        api_key: str,
        *,
        base_url: str = "https://v3.football.api-sports.io",
        host: str | None = None,
        timezone: str = "Africa/Kinshasa",
        timeout_seconds: int = 15,
    ) -> None:
        if not api_key:
            raise OfficialMatchesProviderError("Clé API-Football manquante.")

        self.base_url = base_url.rstrip("/")
        self.host = host
        self.timezone = timezone
        self.timeout_seconds = timeout_seconds

        # API-Sports supports two modes:
        # - Direct endpoint with x-apisports-key
        # - RapidAPI endpoint with X-RapidAPI-* headers
        if "rapidapi.com" in self.base_url:
            rapid_host = host or "api-football-v1.p.rapidapi.com"
            self._headers = {
                "X-RapidAPI-Key": api_key,
                "X-RapidAPI-Host": rapid_host,
            }
        else:
            self._headers = {
                "x-apisports-key": api_key,
            }

    def fetch_matches(self, day: str = "today") -> list[dict[str, str]]:
        target_date = self._resolve_target_date(day)

        try:
            with httpx.Client(base_url=self.base_url, timeout=self.timeout_seconds, headers=self._headers) as client:
                response = client.get(
                    "/v3/fixtures",
                    params={
                        "date": target_date.isoformat(),
                        "timezone": self.timezone,
                    },
                )
                response.raise_for_status()
                payload = response.json()
        except httpx.HTTPError as exc:
            raise OfficialMatchesProviderError(f"Erreur API-Football: {exc}") from exc
        except ValueError as exc:
            raise OfficialMatchesProviderError("Réponse JSON invalide depuis API-Football.") from exc

        raw_matches = payload.get("response")
        if not isinstance(raw_matches, list):
            raise OfficialMatchesProviderError("Format inattendu renvoyé par API-Football.")

        matches: list[dict[str, str]] = []
        for item in raw_matches:
            try:
                home = str(item["teams"]["home"]["name"]).strip()
                away = str(item["teams"]["away"]["name"]).strip()
            except (KeyError, TypeError, ValueError):
                continue

            time_or_score = self._format_time_or_score(item)
            if home and away:
                matches.append(
                    {
                        "home": home,
                        "time_or_score": time_or_score,
                        "away": away,
                    }
                )

        return matches

    @staticmethod
    def _resolve_target_date(day: str) -> datetime.date:
        now = datetime.now(UTC)
        if day == "tomorrow":
            now += timedelta(days=1)
        return now.date()

    def _format_time_or_score(self, item: dict) -> str:
        fixture = item.get("fixture") or {}
        status = fixture.get("status") or {}
        status_short = str(status.get("short") or "").strip().upper()

        goals = item.get("goals") or {}
        home_goals = goals.get("home")
        away_goals = goals.get("away")

        if home_goals is not None and away_goals is not None and status_short not in {"NS", "TBD"}:
            return f"{home_goals}-{away_goals}"

        fixture_date = fixture.get("date")
        if isinstance(fixture_date, str) and fixture_date:
            try:
                dt = datetime.fromisoformat(fixture_date.replace("Z", "+00:00"))
                return dt.strftime("%H:%M")
            except ValueError:
                pass

        return "N/A"

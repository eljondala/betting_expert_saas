from __future__ import annotations

from typing import Any

from app.scrapers.base_scraper import BaseScraper
from app.scrapers.betika_client import BetikaClient, extract_market_odds, parse_datetime
from app.services.match_reconciliation import build_sofascore_enrichment
from app.services.sofascore_client import SofaScoreClient


class FootballScraper(BaseScraper):
    def __init__(self):
        super().__init__(sport_name="Football", target_url="https://betika.com/fr-cd/live/football")
        self.live_client = BetikaClient(base_url="https://live-cd.betika.com")
        self.prematch_client = BetikaClient(base_url="https://api.betika.com")
        self.sofascore_client = SofaScoreClient()
        self._last_matches: dict[str, dict[str, Any]] = {}

    def _fetch_raw_matches(self) -> list[dict[str, Any]]:
        # Fetch live matches
        live_payload = self.live_client.get_json(
            "/v1/uo/matches",
            params={"page": 1, "limit": 1000, "sub_type_id": "1,186,340", "sport": 3, "sort": 1},
        )
        live_matches = list(live_payload.get("data") or [])
        for m in live_matches:
            m["is_live"] = True

        # Fetch upcoming matches for today
        prematch_payload = self.prematch_client.get_json(
            "/v1/uo/matches",
            params={"page": 1, "limit": 100, "tab": "today", "sub_type_id": "1,186,340", "sport": 14, "sort": 1},
        )
        prematch_matches = list(prematch_payload.get("data") or [])
        for m in prematch_matches:
            m["is_live"] = False

        # Combine, favoring live if duplicated (by match_id)
        combined = {}
        for m in prematch_matches + live_matches:
            match_id = str(m.get("match_id"))
            combined[match_id] = m
            
        return list(combined.values())

    def _shape_match(self, raw_match: dict[str, Any]) -> dict[str, Any]:
        home_team = raw_match.get("home_team") or ""
        away_team = raw_match.get("away_team") or ""
        match_id = str(raw_match.get("match_id") or f"{home_team}-{away_team}")
        shaped_match = {
            "match_id": match_id,
            "home": home_team,
            "away": away_team,
            "odds": extract_market_odds(raw_match),
            "start_time": parse_datetime(raw_match.get("start_time")),
            "metadata": {
                "sport_id": raw_match.get("sport_id"),
                "sport_name": raw_match.get("sport_name"),
                "category": raw_match.get("category"),
                "category_id": raw_match.get("category_id"),
                "competition": raw_match.get("competition_name") or raw_match.get("competition"),
                "competition_id": raw_match.get("competition_id"),
                "match_status": raw_match.get("match_status"),
                "event_status": raw_match.get("event_status"),
                "live_match_status": raw_match.get("live_match_status"),
            },
            "live_stats": self.fetch_live_stats(match_id, raw_match=raw_match),
        }
        self._last_matches[match_id] = shaped_match
        return shaped_match

    def fetch_todays_fixtures(self) -> list[dict[str, Any]]:
        self._last_matches = {}
        fixtures = [self._shape_match(raw_match) for raw_match in self._fetch_raw_matches()]

        sofascore_events = self.sofascore_client.get_live_events("football")
        event_stats_cache: dict[int, dict[str, Any]] = {}
        event_h2h_cache: dict[int, list[dict[str, Any]]] = {}
        team_last_cache: dict[int, list[dict[str, Any]]] = {}

        for fixture in fixtures:
            enrichment = build_sofascore_enrichment(
                sport_slug="football",
                fixture=fixture,
                sofascore_events=sofascore_events,
                client=self.sofascore_client,
                event_stats_cache=event_stats_cache,
                event_h2h_cache=event_h2h_cache,
                team_last_cache=team_last_cache,
            )
            fixture_metadata = dict(fixture.get("metadata") or {})
            if enrichment is not None:
                fixture_metadata["h2h"] = enrichment.get("h2h")
                fixture_metadata["recent_form"] = enrichment.get("recent_form")
                fixture_metadata["sofascore"] = enrichment

                live_stats = dict(fixture.get("live_stats") or {})
                live_stats["sofascore_event_id"] = enrichment.get("event_id")
                live_stats["sofascore_matching_score"] = enrichment.get("matching_score")
                live_stats["sofascore_statistics"] = enrichment.get("live_statistics")
                fixture["live_stats"] = live_stats

            fixture["metadata"] = fixture_metadata

        return fixtures

    def fetch_live_stats(self, match_id: str, raw_match: dict[str, Any] | None = None) -> dict[str, Any]:
        match = raw_match or self._last_matches.get(match_id)
        if match is None:
            for candidate in self._fetch_raw_matches():
                if str(candidate.get("match_id")) == match_id:
                    match = candidate
                    break

        if match is None:
            return {"match_id": match_id, "status": "unknown"}

        home_team = match.get("home_team") or match.get("home")
        away_team = match.get("away_team") or match.get("away")

        return {
            "match_id": match_id,
            "category": match.get("category"),
            "competition": match.get("competition_name") or match.get("competition"),
            "status": match.get("status"),
            "match_status": match.get("match_status"),
            "event_status": match.get("event_status"),
            "live_match_status": match.get("live_match_status"),
            "current_score": match.get("current_score"),
            "ht_score": match.get("ht_score"),
            "ft_score": match.get("ft_score"),
            "set_score": match.get("set_score"),
            "home_team": home_team,
            "away_team": away_team,
            "home_corners": match.get("home_corners"),
            "away_corners": match.get("away_corners"),
            "home_red_card": match.get("home_red_card"),
            "away_red_card": match.get("away_red_card"),
            "home_yellow_card": match.get("home_yellow_card"),
            "away_yellow_card": match.get("away_yellow_card"),
            "match_time": match.get("match_time"),
            "current_timestamp": match.get("current_timestamp"),
            "odds": extract_market_odds(match),
        }

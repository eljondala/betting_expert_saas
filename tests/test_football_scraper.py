import unittest
from unittest.mock import patch

from app.scrapers.football_scraper import FootballScraper


class FootballScraperTests(unittest.TestCase):
    def test_fetch_todays_fixtures_keeps_fixture_without_sofascore_enrichment(self) -> None:
        scraper = FootballScraper()
        raw_match = {
            "match_id": "fixture-1",
            "home_team": "Team A",
            "away_team": "Team B",
            "start_time": "2026-07-26T20:00:00",
            "odds": [],
        }

        with patch.object(scraper, "_fetch_raw_matches", return_value=[raw_match]), \
             patch.object(scraper, "fetch_live_stats", return_value={}), \
             patch("app.scrapers.football_scraper.build_sofascore_enrichment", return_value=None), \
             patch.object(scraper.sofascore_client, "get_live_events", return_value=[]):
            fixtures = scraper.fetch_todays_fixtures()

        self.assertEqual(len(fixtures), 1)
        self.assertEqual(fixtures[0]["home"], "Team A")
        self.assertEqual(fixtures[0]["away"], "Team B")


if __name__ == "__main__":
    unittest.main()

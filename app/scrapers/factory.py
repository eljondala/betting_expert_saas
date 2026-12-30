from __future__ import annotations

from app.scrapers.basketball_scraper import BasketballScraper
from app.scrapers.football_scraper import FootballScraper
from app.scrapers.tennis_scraper import TennisScraper


class ScraperFactory:
    _registry = {
        "football": FootballScraper,
        "basketball": BasketballScraper,
        "tennis": TennisScraper,
    }

    @classmethod
    def create(cls, sport_slug: str):
        scraper_class = cls._registry.get(sport_slug.lower())
        if scraper_class is None:
            raise ValueError(f"Unsupported sport: {sport_slug}")
        return scraper_class()

    @classmethod
    def supported_sports(cls) -> list[str]:
        return sorted(cls._registry.keys())

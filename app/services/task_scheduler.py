from __future__ import annotations

import logging
from datetime import UTC, datetime

from app.extensions import scheduler
from app.models import Match, Sport, ensure_sport, upsert_match
from app.schemas import FixtureData
from app.scrapers.factory import ScraperFactory
from app.services.imbalance_store import save_imbalance_results
from daily_algo_scanner import DailyBettingScanner

logger = logging.getLogger(__name__)

SPORT_SEEDS = {
    "football": {"name": "Football", "description": "Analyse 1N2, corners, BTTS et value bets."},
    "basketball": {"name": "Basketball", "description": "Analyse handicaps, totals et quarters."},
    "tennis": {"name": "Tennis", "description": "Analyse sets, jeux, break points et momentum."},
}


def schedule_daily_algo_scan() -> None:
    print("🚀 [SCHEDULER] Démarrage du scan IA des matchs du jour...")
    scanner = DailyBettingScanner(limit=None, sleep_seconds=2.0)
    results = scanner.run_daily_scan(limit=10)
    save_imbalance_results(results)
    print("✅ [SCHEDULER] Scan IA terminé.")


def ensure_scheduler_started(app) -> None:
    if not app.config.get("ENABLE_SCHEDULER", True):
        return

    with app.app_context():
        seed_reference_data()

    if scheduler.running:
        return

    scheduler.add_job(
        _refresh_all_sports_safe,
        trigger="interval",
        minutes=5,
        args=[app],
        id="refresh-all-sports",
        next_run_time=datetime.now(UTC),
        replace_existing=True,
    )
    scheduler.add_job(
        schedule_daily_algo_scan,
        trigger="cron",
        hour=8,
        minute=0,
        id="daily-gemini-scan",
        replace_existing=True,
    )
    scheduler.start()


def _refresh_all_sports_safe(app) -> None:
    try:
        refresh_all_sports(app)
    except Exception as exc:
        logger.warning("Skipping sports refresh because live data sources are unavailable: %s", exc)


def seed_reference_data() -> None:
    for slug, payload in SPORT_SEEDS.items():
        ensure_sport(slug=slug, name=payload["name"], description=payload["description"])


def _upsert_match(sport: Sport, fixture: FixtureData) -> Match:
    return upsert_match(
        sport,
        {
            "match_id": fixture.match_id,
            "home": fixture.home,
            "away": fixture.away,
            "start_time": fixture.start_time,
            "odds": fixture.odds,
            "metadata": fixture.metadata,
            "live_stats": {},
        },
    )


def refresh_all_sports(app) -> None:
    with app.app_context():
        seed_reference_data()

        for slug in ScraperFactory.supported_sports():
            try:
                scraper = ScraperFactory.create(slug)
                sport = ensure_sport(slug=slug, name=slug.title(), description=None)
                if sport is None:
                    continue

                for raw_fixture in scraper.fetch_todays_fixtures():
                    fixture = FixtureData.from_payload(raw_fixture)
                    match = _upsert_match(sport, fixture)
                    match.live_payload = raw_fixture.get("live_stats") or scraper.fetch_live_stats(fixture.match_id)
                    match.status = "live" if match.live_payload else "scheduled"
            except Exception as exc:
                logger.warning("Skipping refresh for %s because the scraper failed: %s", slug, exc)

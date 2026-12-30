import datetime
import json
import os
import time
from typing import Any

import requests

from app.services.ai_engine import BettingExpertAI


class DailyBettingScanner:
    def __init__(self, limit: int | None = None, sleep_seconds: float = 2.0):
        self.limit = limit
        self.sleep_seconds = sleep_seconds
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "application/json",
            "Cache-Control": "no-cache",
            "Referer": "https://www.sofascore.com/",
        }
        self.ai = BettingExpertAI()

    def get_todays_matches(self) -> list[dict[str, Any]]:
        today = datetime.datetime.now().strftime("%Y-%m-%d")
        print(f"📅 Récupération des matchs pour le : {today}")
        url = f"https://api.sofascore.com/api/v1/sport/football/scheduled-events/{today}"

        try:
            response = requests.get(url, headers=self.headers, timeout=15)
            response.raise_for_status()
            events = response.json().get("events", [])
            print(f"✅ {len(events)} matchs trouvés pour aujourd'hui.")
            return events
        except Exception as exc:
            print(f"❌ Erreur de connexion à SofaScore : {exc}")
            return []

    def get_match_statistics(self, event_id: int) -> dict[str, Any] | None:
        url = f"https://api.sofascore.com/api/v1/event/{event_id}/pregame-form"
        try:
            response = requests.get(url, headers=self.headers, timeout=10)
            response.raise_for_status()
            return response.json()
        except Exception as exc:
            print(f"   ⚠️ Impossible de récupérer les stats de l'événement {event_id}: {exc}")
            return None

    def run_daily_scan(self, limit: int | None = None) -> list[dict[str, Any]]:
        events = self.get_todays_matches()
        events_to_process = events[: limit if limit is not None else self.limit]
        results: list[dict[str, Any]] = []

        for event in events_to_process:
            event_id = event.get("id")
            home_team = (event.get("homeTeam") or {}).get("name", "Inconnu")
            away_team = (event.get("awayTeam") or {}).get("name", "Inconnu")
            tournament = (event.get("tournament") or {}).get("name", "Inconnu")

            print(f"\n⚽ Analyse : {home_team} vs {away_team} ({tournament})")
            stats = self.get_match_statistics(event_id)
            if not stats or "homeTeam" not in stats:
                print("   ➡️ Pas de statistiques de classement disponibles pour ce match ; passage.")
                continue

            team1_data = {
                "name": home_team,
                "rank": stats.get("homeTeam", {}).get("position"),
                "points": stats.get("homeTeam", {}).get("points"),
                "wins": stats.get("homeTeam", {}).get("wins"),
                "losses": stats.get("homeTeam", {}).get("losses"),
            }
            team2_data = {
                "name": away_team,
                "rank": stats.get("awayTeam", {}).get("position"),
                "points": stats.get("awayTeam", {}).get("points"),
                "wins": stats.get("awayTeam", {}).get("wins"),
                "losses": stats.get("awayTeam", {}).get("losses"),
            }

            print("   🧠 Évaluation par Gemini en cours...")
            analysis = self.ai.analyze_match_imbalance(team1_data, team2_data)
            result = {
                "event_id": event_id,
                "home_team": home_team,
                "away_team": away_team,
                "tournament": tournament,
                "analysis": analysis,
            }
            results.append(result)
            print(json.dumps(result, ensure_ascii=False, indent=2))
            time.sleep(self.sleep_seconds)

        return results


if __name__ == "__main__":
    scanner = DailyBettingScanner(limit=5)
    scanner.run_daily_scan()

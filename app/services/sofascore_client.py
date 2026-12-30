from __future__ import annotations

import logging
from typing import Any

import httpx

logger = logging.getLogger(__name__)


class SofaScoreClient:
    """
    Client HTTP pour interagir avec l'API publique de Sofascore.
    Permet de récupérer des événements en direct, des statistiques et des historiques de matchs.
    """
    BASE_URLS = [
        "https://api.sofascore.com/api/v1",
        "https://www.sofascore.com/api/v1",
    ]
    VALID_SPORTS = {"football", "basketball", "tennis"}

    # Browser-like headers reduce request blocks from anti-bot filters.
    HEADERS = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
        "Accept": "*/*",
        "Accept-Language": "fr-FR,fr;q=0.9,en-US;q=0.8,en;q=0.7",
        "Referer": "https://www.sofascore.com/",
        "Origin": "https://www.sofascore.com",
    }

    def __init__(self, timeout: int = 10):
        self.timeout = timeout
        self.session = httpx.Client(headers=self.HEADERS, follow_redirects=True)

    def _get(self, endpoint: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        for base_url in self.BASE_URLS:
            url = f"{base_url}{endpoint}"
            try:
                response = self.session.get(url, params=params, timeout=self.timeout)
                if response.status_code == 200:
                    return response.json()
                if response.status_code == 404:
                    logger.debug("SofaScore API endpoint unavailable (404) for %s", url)
                else:
                    logger.warning("SofaScore API HTTP error %s for %s", response.status_code, url)
            except Exception as getattr_exc:
                logger.error("Unexpected SofaScore error for %s: %s", url, getattr_exc)
        return {}

    def get_live_events(self, sport: str) -> list[dict[str, Any]]:
        """
        Récupère tous les événements en direct pour un sport donné.
        
        Args:
            sport (str): Le nom du sport (ex: 'football', 'basketball').
            
        Returns:
            list[dict[str, Any]]: Liste des événements en direct.
        """
        sport_slug = str(sport or "").strip().lower()
        if sport_slug not in self.VALID_SPORTS:
            return []
        data = self._get(f"/sport/{sport_slug}/events/live")
        return list(data.get("events") or [])

    def get_team_last_matches(self, team_id: int | str | None) -> list[dict[str, Any]]:
        """
        Récupère les derniers matchs (historique récent) d'une équipe spécifique.
        
        Args:
            team_id (int | str | None): L'identifiant Sofascore de l'équipe.
            
        Returns:
            list[dict[str, Any]]: Liste des derniers événements de l'équipe.
        """
        if team_id in (None, ""):
            return []
        data = self._get(f"/team/{team_id}/events/last/0")
        return list(data.get("events") or [])

    def get_event_h2h(self, event_id: int | str | None) -> list[dict[str, Any]]:
        """
        Récupère l'historique des confrontations directes (Head-to-Head) pour un événement.
        
        Args:
            event_id (int | str | None): L'identifiant de l'événement Sofascore.
            
        Returns:
            list[dict[str, Any]]: Liste des événements H2H.
        """
        if event_id in (None, ""):
            return []
        data = self._get(f"/event/{event_id}/h2h/events")
        return list(data.get("events") or [])

    def get_event_stats(self, event_id: int | str | None) -> dict[str, Any]:
        """
        Récupère les statistiques détaillées (possession, tirs, etc.) pour un événement donné.
        
        Args:
            event_id (int | str | None): L'identifiant de l'événement Sofascore.
            
        Returns:
            dict[str, Any]: Dictionnaire contenant les statistiques du match.
        """
        if event_id in (None, ""):
            return {}
        data = self._get(f"/event/{event_id}/statistics")
        return dict(data.get("statistics") or {})

    def get_pregame_form(self, event_id: int | str | None) -> dict[str, Any]:
        if event_id in (None, ""):
            return {}
        data = self._get(f"/event/{event_id}/pregame-form")
        
        home_data = data.get("homeTeam", {})
        away_data = data.get("awayTeam", {})
        
        if not home_data and not away_data:
            return {}
            
        return {
            "home_rank": home_data.get("position"),
            "home_points": home_data.get("points"),
            "home_wins": home_data.get("wins"),
            "home_losses": home_data.get("losses"),
            "away_rank": away_data.get("position"),
            "away_points": away_data.get("points"),
            "away_wins": away_data.get("wins"),
            "away_losses": away_data.get("losses"),
        }

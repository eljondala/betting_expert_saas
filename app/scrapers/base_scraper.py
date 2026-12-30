from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class BaseScraper(ABC):
    """
    Classe de base abstraite pour tous les scrapers de données sportives.
    Définit le contrat (interface) que chaque scraper spécifique à un sport doit implémenter.
    """
    def __init__(self, sport_name: str, target_url: str):
        """
        Initialise le scraper.

        Args:
            sport_name (str): Nom du sport (ex: 'football', 'basketball').
            target_url (str): URL cible pour récupérer les données.
        """
        self.sport_name = sport_name
        self.target_url = target_url

    @abstractmethod
    def fetch_todays_fixtures(self) -> list[dict[str, Any]]:
        """
        Récupère et normalise la liste des matchs prévus aujourd'hui.

        Returns:
            list[dict[str, Any]]: Une liste de dictionnaires contenant les détails de chaque match.
        """

    @abstractmethod
    def fetch_live_stats(self, match_id: str) -> dict[str, Any]:
        """
        Récupère les statistiques en direct pour un match spécifique.

        Args:
            match_id (str): Identifiant externe du match.

        Returns:
            dict[str, Any]: Un dictionnaire contenant les statistiques en direct.
        """

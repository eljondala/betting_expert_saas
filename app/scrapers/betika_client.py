from __future__ import annotations

from datetime import datetime
from typing import Any
import json
import urllib.parse
import urllib.request


class BetikaClient:
    """
    Client HTTP pour interagir avec l'API publique (non officielle) de Betika.
    Permet de récupérer les matchs et les cotes en direct.
    """
    def __init__(self, base_url: str = "https://live-cd.betika.com"):
        self.base_url = base_url.rstrip("/")
        self.user_agent = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/148.0.0.0 Safari/537.36"

    def get_json(self, path: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        """
        Effectue une requête GET et retourne le JSON parsé.
        
        Args:
            path (str): Le chemin de l'API (ex: '/v1/events').
            params (dict, optional): Paramètres de requête (query string).
            
        Returns:
            dict[str, Any]: Le corps de la réponse au format JSON.
        """
        url = f"{self.base_url}{path}"
        if params:
            query = urllib.parse.urlencode(params, doseq=True)
            url = f"{url}?{query}"

        request = urllib.request.Request(
            url,
            headers={"User-Agent": self.user_agent, "Accept": "application/json"},
        )
        
        try:
            with urllib.request.urlopen(request, timeout=20) as response:
                payload = response.read().decode("utf-8", "ignore")
            return json.loads(payload)
        except Exception as e:
            print(f"❌ ERREUR BETIKA_CLIENT ({url}): {e}")
            return {}


def parse_datetime(value: str | None) -> datetime | None:
    if not value:
        return None
    normalized = value.replace(" ", "T", 1)
    try:
        return datetime.fromisoformat(normalized)
    except ValueError:
        return None


def extract_market_odds(match: dict[str, Any]) -> dict[str, float]:
    """
    Extrait les cotes principales (1X2 ou Winner) d'un match Betika.
    Normalise les clés pour qu'elles soient standard ('1', 'X', '2').
    
    Args:
        match (dict): Les données d'un événement depuis l'API Betika.
        
    Returns:
        dict[str, float]: Un dictionnaire des cotes (ex: {'1': 2.1, 'X': 3.0, '2': 3.5}).
    """
    odds_map: dict[str, float] = {}

    def store_aliases(home: float | None = None, draw: float | None = None, away: float | None = None) -> None:
        if home is not None:
            odds_map.update({"1": home, "home": home})
        if draw is not None:
            odds_map.update({"X": draw, "N": draw, "draw": draw})
        if away is not None:
            odds_map.update({"2": away, "away": away})

    for market in match.get("odds") or []:
        market_name = str(market.get("name", "")).strip().lower()
        try:
            sub_type_id = int(market.get("sub_type_id", 0) or 0)
        except (TypeError, ValueError):
            sub_type_id = 0
        if market_name not in {"1x2", "winner", "1x2 / winner"} and sub_type_id != 1:
            continue

        ordered_values: list[float | None] = [None, None, None]
        for odd in market.get("odds") or []:
            value = odd.get("odd_value")
            try:
                numeric_value = float(value)
            except (TypeError, ValueError):
                continue

            outcome_id = str(odd.get("outcome_id") or "").strip()
            display = str(odd.get("display", "")).strip().upper()
            odd_key = str(odd.get("odd_key", "")).strip().upper()
            
            if odd_key == "1" or outcome_id == "1" or display == "1":
                ordered_values[0] = numeric_value
            elif odd_key in {"X", "3"} or outcome_id == "2" or display in {"X", "N", "NUL", "MATCH NUL", "DRAW", "MATCH DRAW"}:
                ordered_values[1] = numeric_value
            elif odd_key == "2" or outcome_id == "3" or display == "2":
                ordered_values[2] = numeric_value

        store_aliases(*ordered_values)
        if odds_map:
            return odds_map

    for key, alias in (("home_odd", "1"), ("neutral_odd", "N"), ("away_odd", "2")):
        try:
            value = match.get(key)
            if value is not None:
                numeric_value = float(value)
                if alias == "1":
                    store_aliases(home=numeric_value)
                elif alias == "N":
                    store_aliases(draw=numeric_value)
                elif alias == "2":
                    store_aliases(away=numeric_value)
        except (TypeError, ValueError):
            continue

    return odds_map

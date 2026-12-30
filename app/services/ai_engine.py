from __future__ import annotations

import json
import os
import re
from typing import Any

from app.schemas import BettingAnalysis


class BettingExpertAI:
    """
    Service responsable de l'interaction avec l'API Google Gemini (ou un modèle fallback)
    pour analyser les données sportives et générer des pronostics pertinents (value bets).
    """
    def __init__(self, api_key: str | None = None, model_name: str | None = None):
        """
        Initialise le moteur IA.
        
        Args:
            api_key (str | None): Clé API Google/Gemini. Si None, tente de lire depuis l'environnement.
            model_name (str | None): Nom du modèle Gemini à utiliser.
        """
        self.model_name = model_name or os.getenv("GEMINI_MODEL", "gemini-flash-latest")
        self.api_key = api_key or os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY")
        self.client = None
        self._types = None
        if self.api_key:
            self._load_client()

    def _load_client(self) -> None:
        if self.client is not None:
            return
        try:
            from google import genai
            from google.genai import types

            self.client = genai.Client(api_key=self.api_key)
            self._types = types
        except Exception:
            self.client = None
            self._types = None

    def _to_float(self, value: Any) -> float | None:
        try:
            if value is None or value == "":
                return None
            return float(value)
        except (TypeError, ValueError):
            return None

    def _extract_context(self, match_data: dict[str, Any], live_stats: dict[str, Any]) -> dict[str, Any]:
        metadata = match_data.get("metadata") or {}
        odds = match_data.get("odds") or {}

        h2h = metadata.get("h2h") or {
            "last_5": "Indisponible",
            "over_25_rate": "Indisponible",
            "home_wins": "Indisponible",
            "away_wins": "Indisponible",
        }
        recent_form = metadata.get("recent_form") or {
            "home_ppg": "Indisponible",
            "away_ppg": "Indisponible",
            "home_avg_goals_or_sets": "Indisponible",
            "away_avg_goals_or_sets": "Indisponible",
        }

        score = live_stats.get("current_score") or live_stats.get("ft_score") or "-:-"
        timer = live_stats.get("match_time") or live_stats.get("live_match_status") or live_stats.get("status") or "Inconnu"

        return {
            "sport": match_data.get("sport") or "Unknown",
            "home_team": match_data.get("home_team") or match_data.get("home"),
            "away_team": match_data.get("away_team") or match_data.get("away"),
            "score": score,
            "timer": timer,
            "odds": {
                "1": self._to_float(odds.get("home") or odds.get("1")),
                "X": self._to_float(odds.get("draw") or odds.get("X") or odds.get("N")),
                "2": self._to_float(odds.get("away") or odds.get("2")),
            },
            "h2h": h2h,
            "recent_form": recent_form,
            "live_stats": live_stats,
        }

    def _edge_from_odds(self, odds: dict[str, Any]) -> float:
        prices = [self._to_float(odds.get("1")), self._to_float(odds.get("X")), self._to_float(odds.get("2"))]
        prices = [price for price in prices if price and price > 1.01]
        if not prices:
            return 0.0
        implied = sum(1.0 / price for price in prices)
        overround = max(0.0, implied - 1.0)
        return round(max(0.0, overround * 100 * 0.55), 1)

    def _risk_from_confidence(self, confidence: float) -> str:
        if confidence >= 72:
            return "Faible"
        if confidence >= 50:
            return "Modere"
        return "Eleve"

    def _coerce_numeric(self, value: Any, default: float | None = None) -> float | None:
        try:
            if value is None or value == "":
                return default
            return float(value)
        except (TypeError, ValueError):
            return default

    def _normalize_team_stats(self, team_data: dict[str, Any]) -> dict[str, Any]:
        return {
            "name": str(team_data.get("name") or team_data.get("team_name") or team_data.get("team") or "Équipe inconnue"),
            "rank": int(self._coerce_numeric(team_data.get("rank"), 999) or 999),
            "points": float(self._coerce_numeric(team_data.get("points"), 0.0) or 0.0),
            "wins": int(self._coerce_numeric(team_data.get("wins"), 0) or 0),
            "losses": int(self._coerce_numeric(team_data.get("losses"), 0) or 0),
        }

    def _fallback_imbalance_analysis(self, team1_data: dict[str, Any], team2_data: dict[str, Any]) -> dict[str, Any]:
        t1 = self._normalize_team_stats(team1_data)
        t2 = self._normalize_team_stats(team2_data)

        rank_gap = abs(t1["rank"] - t2["rank"])
        points_gap = abs(t1["points"] - t2["points"])
        wins_gap = abs(t1["wins"] - t2["wins"])
        is_imbalanced = rank_gap >= 8 or points_gap >= 20 or wins_gap >= 8

        confidence = min(10.0, max(1.0, 2.0 + (rank_gap * 0.2) + (points_gap * 0.05) + (wins_gap * 0.2)))
        justification = (
            f"Écart de classement {rank_gap} places, écart de points {points_gap} et écart de victoires {wins_gap}."
            if is_imbalanced
            else f"Les métriques restent relativement proches (classement {rank_gap}, points {points_gap}, victoires {wins_gap})."
        )

        return {
            "desequilibre_valide": is_imbalanced,
            "score_confiance": round(confidence, 1),
            "justification": justification,
        }

    def _fallback_analysis(self, sport: str, match_data: dict[str, Any], live_stats: dict[str, Any]) -> dict[str, Any]:
        context = self._extract_context(match_data, live_stats)
        edge = self._edge_from_odds(context["odds"])
        confidence = min(78.0, max(44.0, 52.0 + edge))
        recommendation = "Victoire Domicile" if context["odds"].get("1") else "Match Winner"

        key_arguments = [
            f"Score actuel {context['score']} avec chrono/statut {context['timer']}.",
            f"Cotes Betika observees: 1={context['odds'].get('1')}, X={context['odds'].get('X')}, 2={context['odds'].get('2')}.",
            f"H2H/Forme: H2H={context['h2h']}, Forme recente={context['recent_form']}.",
        ]

        payload = {
            "recommendation": recommendation,
            "value_edge": f"+{edge}% Value",
            "confidence_score": confidence,
            "risk_level": self._risk_from_confidence(confidence),
            "key_arguments": key_arguments,
            "summary": "La recommendation reste opportuniste et fondee sur la photo instantanee des cotes live. Confirmer l'edge apres verification des absences et du momentum reel.",
        }
        return BettingAnalysis.from_payload(payload).to_dict()

    def analyze_match_imbalance(self, team1_data: dict[str, Any], team2_data: dict[str, Any]) -> dict[str, Any]:
        """
        Évalue si un match présente un grand déséquilibre entre deux équipes.
        Le résultat est volontairement structuré pour faciliter l'affichage côté dashboard ou API.
        """
        if self.client is None and self.api_key:
            self._load_client()

        if self.client is None:
            return self._fallback_imbalance_analysis(team1_data, team2_data)

        t1 = self._normalize_team_stats(team1_data)
        t2 = self._normalize_team_stats(team2_data)

        system_instruction = (
            "Tu es un analyste expert en paris sportifs. Réponds uniquement avec un JSON strictement valide. "
            "Les clés attendues sont desequilibre_valide, score_confiance et justification."
        )
        prompt = f"""
Analyse le déséquilibre entre ces deux équipes selon trois critères : classement, points/buts et victoires/défaites.

ÉQUIPE 1 ({t1['name']}) :
- Classement : {t1['rank']}
- Points/Buts : {t1['points']}
- Victoires : {t1['wins']} | Défaites : {t1['losses']}

ÉQUIPE 2 ({t2['name']}) :
- Classement : {t2['rank']}
- Points/Buts : {t2['points']}
- Victoires : {t2['wins']} | Défaites : {t2['losses']}

Produit UNIQUEMENT ce JSON :
{{
  "desequilibre_valide": true,
  "score_confiance": 7.5,
  "justification": "explication courte"
}}
"""

        try:
            response = self.client.models.generate_content(
                model=self.model_name,
                contents=prompt,
                config=self._types.GenerateContentConfig(
                    system_instruction=system_instruction,
                    temperature=0.1,
                    response_mime_type="application/json",
                ),
            )
            raw_text = (response.text or "{}").strip()
            if raw_text.startswith("```"):
                raw_text = raw_text.strip("`").strip()
                if raw_text.lower().startswith("json"):
                    raw_text = raw_text[4:].strip()
            payload = json.loads(raw_text)
            payload["desequilibre_valide"] = bool(payload.get("desequilibre_valide", False))
            payload["score_confiance"] = max(1.0, min(10.0, float(payload.get("score_confiance", 1.0))))
            payload["justification"] = str(payload.get("justification", ""))
            return payload
        except Exception as e:
            print(f"❌ ERREUR GEMINI (analyze_match_imbalance): {e}")
            return self._fallback_imbalance_analysis(team1_data, team2_data)

    def evaluate_bet(self, sport: str, match_data: dict[str, Any], live_stats: dict[str, Any]) -> dict[str, Any]:
        """
        Évalue un pari potentiel pour un match donné en envoyant un prompt structuré à Gemini.
        Si Gemini échoue ou n'est pas configuré, un fallback heuristique est utilisé.

        Args:
            sport (str): Le sport (ex: 'football').
            match_data (dict): Données statiques du match (équipes, cotes initiales, H2H).
            live_stats (dict): Statistiques en direct (score actuel, temps).

        Returns:
            dict[str, Any]: Un dictionnaire contenant l'analyse structurée (recommandation, confiance, etc.).
        """
        if self.client is None and self.api_key:
            self._load_client()

        if self.client is None:
            return self._fallback_analysis(sport, match_data, live_stats)

        context = self._extract_context(match_data, live_stats)

        system_instruction = (
            "Tu es QuantEdge, analyste de trading sportif pour desk professionnel. "
            "Interdiction absolue de phrases vagues ou marketing. "
            "Chaque argument doit citer explicitement au moins un chiffre issu des donnees d'entree. "
            "Ton JSON de sortie doit etre strict, sans texte hors JSON, et respecter les cles demandees. "
            "Si une donnee manque, ecris 'Indisponible' mais continue l'analyse de maniere robuste."
        )

        prompt = f"""
Contexte match live:
- Sport: {sport}
- Match: {context['home_team']} vs {context['away_team']}
- Score actuel: {context['score']}
- Temps / set: {context['timer']}

Cotes Betika principales:
- 1: {context['odds'].get('1')}
- X: {context['odds'].get('X')}
- 2: {context['odds'].get('2')}

Historique H2H:
{context['h2h']}

Forme recente (PPG, buts/sets):
{context['recent_form']}

Autres stats live:
{context['live_stats']}

Produit UNIQUEMENT ce JSON:
{{
    "recommendation": "string",
    "value_edge": "+x.x% Value",
    "confidence_score": 0-100,
    "risk_level": "Faible|Modere|Eleve",
    "key_arguments": ["arg1", "arg2", "arg3"],
    "summary": "2 phrases max"
}}
"""

        try:
            response = self.client.models.generate_content(
                model=self.model_name,
                contents=prompt,
                config=self._types.GenerateContentConfig(
                    system_instruction=system_instruction,
                    temperature=0.2,
                    response_mime_type="application/json",
                ),
            )
            payload = json.loads(response.text or "{}")
            if isinstance(payload.get("confidence_score"), str):
                numbers = re.findall(r"\d+(?:\.\d+)?", payload["confidence_score"])
                payload["confidence_score"] = float(numbers[0]) if numbers else 0.0
            return BettingAnalysis.from_payload(payload).to_dict()
        except Exception as e:
            print(f"❌ ERREUR GEMINI (evaluate_bet): {e}")
            return self._fallback_analysis(sport, match_data, live_stats)

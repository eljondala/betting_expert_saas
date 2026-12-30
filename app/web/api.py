from __future__ import annotations

import csv
import io

from flask import Blueprint, Response, abort, jsonify, request

from app.models import add_prediction, get_match_by_id, get_sport_by_slug, list_matches, list_predictions, list_sports
from app.services.ai_engine import BettingExpertAI
from app.services.imbalance_store import load_recent_imbalance_matches
from app.scrapers.factory import ScraperFactory

api_bp = Blueprint("api", __name__)


@api_bp.get("/health")
def health():
    """
    Vérifie l'état de l'API.

    Returns:
        Response: Objet JSON avec le statut.
    """
    return jsonify({"status": "ok"})


@api_bp.get("/sports")
def sports():
    """
    Récupère la liste de tous les sports supportés par la plateforme.

    Returns:
        Response: Liste d'objets JSON représentant les sports.
    """
    try:
        return jsonify([sport.to_dict() for sport in list_sports()])
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@api_bp.get("/dashboard/summary")
def dashboard_summary():
    try:
        sports = list_sports()
        latest_matches = list_matches()[:50]
        latest_predictions = list_predictions()[:12]

        imbalance_matches = load_recent_imbalance_matches(limit=10)
        return jsonify(
            {
                "sports": [sport.to_dict() for sport in sports],
                "sports_count": len(sports),
                "matches_count": len(latest_matches),
                "live_match_count": sum(1 for match in latest_matches if match.status == "live"),
                "latest_matches": [match.to_dict() for match in latest_matches],
                "latest_predictions": [prediction.to_dict() for prediction in latest_predictions[:8]],
                "imbalance_matches": imbalance_matches,
            }
        )
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@api_bp.get("/matches/<sport_slug>")
def matches_by_sport(sport_slug: str):
    try:
        sport = get_sport_by_slug(sport_slug)
        if sport is None:
            abort(404)
        return jsonify([match.to_dict() for match in sport.matches])
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@api_bp.get("/live/<sport_slug>/<match_external_id>")
def live_stats(sport_slug: str, match_external_id: str):
    try:
        scraper = ScraperFactory.create(sport_slug)
        return jsonify(scraper.fetch_live_stats(match_external_id))
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@api_bp.get("/export/matches")
def export_matches():
    try:
        export_format = request.args.get("format", "json").lower()
        sport_slug = request.args.get("sport")

        matches = list_matches()
        if sport_slug:
            matches = [match for match in matches if match.sport and match.sport.slug == sport_slug]

        if export_format == "csv":
            buffer = io.StringIO()
            writer = csv.writer(buffer)
            writer.writerow(["id", "sport", "external_id", "home_team", "away_team", "status", "home_odds", "draw_odds", "away_odds", "start_time", "updated_at"])
            for match in matches:
                writer.writerow(
                    [
                        match.id,
                        match.sport.slug if match.sport else "",
                        match.external_id or "",
                        match.home_team,
                        match.away_team,
                        match.status,
                        match.home_odds if match.home_odds is not None else "",
                        match.draw_odds if match.draw_odds is not None else "",
                        match.away_odds if match.away_odds is not None else "",
                        match.start_time.isoformat() if match.start_time else "",
                        match.updated_at.isoformat() if match.updated_at else "",
                    ]
                )

            return Response(
                buffer.getvalue(),
                mimetype="text/csv",
                headers={"Content-Disposition": "attachment; filename=betting_matches.csv"},
            )

        return jsonify([match.to_dict() for match in matches])
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@api_bp.post("/analyze/imbalance")
def analyze_imbalance():
    try:
        payload = request.get_json(silent=True) or {}
        ai = BettingExpertAI(model_name=payload.get("model_name"))
        analysis = ai.analyze_match_imbalance(payload.get("team1") or {}, payload.get("team2") or {})
        return jsonify({"analysis": analysis})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@api_bp.post("/analyze/<int:match_id>")
def analyze_match(match_id: int):
    """
    Déclenche l'analyse par l'IA d'un match spécifique et sauvegarde la prédiction.

    Args:
        match_id (int): L'ID interne du match à analyser.

    Returns:
        Response: Résultat de l'analyse IA et les détails de la prédiction sauvegardée.
    """
    try:
        match = get_match_by_id(match_id)
        if match is None:
            abort(404)
        payload = request.get_json(silent=True) or {}
        ai = BettingExpertAI(model_name=payload.get("model_name"))
        analysis = ai.evaluate_bet(
            sport=match.sport.name if match.sport else "Unknown",
            match_data=match.to_dict(),
            live_stats=match.live_payload or {},
        )
        prediction = add_prediction(
            match=match,
            model_name=payload.get("model_name") or ai.model_name,
            payload={
                "input_snapshot": {
                    "sport": match.sport.slug if match.sport else None,
                    "match_id": match.id,
                    "external_id": match.external_id,
                    "home_team": match.home_team,
                    "away_team": match.away_team,
                    "odds": match.to_dict().get("odds"),
                    "live_payload": match.live_payload,
                },
                **analysis,
            },
        )
        return jsonify({"analysis": analysis, "prediction": prediction.to_dict()})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

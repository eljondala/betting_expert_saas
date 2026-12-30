from __future__ import annotations

from flask import Blueprint, render_template, request

from app.models import list_matches, list_predictions, list_sports
from app.services.api_football import ApiFootballError, get_matches
from app.services.imbalance_store import load_recent_imbalance_matches

web_bp = Blueprint("web", __name__)


@web_bp.route("/")
def dashboard():
    sports = list_sports()
    latest_matches = list_matches()[:12]
    latest_predictions = list_predictions()[:8]
    live_match_count = sum(1 for match in latest_matches if match.status == "live")
    imbalance_matches = load_recent_imbalance_matches(limit=6)
    return render_template(
        "dashboard.html",
        sports=sports,
        latest_matches=latest_matches,
        latest_predictions=latest_predictions,
        live_match_count=live_match_count,
        imbalance_matches=imbalance_matches,
    )


@web_bp.route("/matchs-du-jour")
def todays_matches():
    day = (request.args.get("day") or "today").strip().lower()
    if day not in {"today", "tomorrow"}:
        day = "today"

    page_title = "Matchs de demain" if day == "tomorrow" else "Matchs du jour"
    source_url = "https://v3.football.api-sports.io/fixtures"
    source_name = "API-Football"
    error_message = None
    matches = []

    try:
        matches = get_matches(day)
    except ApiFootballError as exc:
        error_message = f"Impossible de récupérer les matchs depuis l'API : {exc}"

    return render_template(
        "todays_matches.html",
        matches=matches,
        source_url=source_url,
        source_name=source_name,
        error_message=error_message,
        current_day=day,
        page_title=page_title,
    )

from __future__ import annotations

from datetime import datetime
import re
from typing import Any

from app.models.sport import Match, Prediction, Sport

SPORTS: list[Sport] = []
MATCHES: list[Match] = []
PREDICTIONS: list[Prediction] = []
_NEXT_IDS = {"sport": 1, "match": 1, "prediction": 1}


def _next_id(key: str) -> int:
    value = _NEXT_IDS[key]
    _NEXT_IDS[key] += 1
    return value


def ensure_sport(slug: str, name: str, description: str | None = None) -> Sport:
    sport = get_sport_by_slug(slug)
    if sport is not None:
        sport.name = name
        sport.description = description
        return sport

    sport = Sport(id=_next_id("sport"), name=name, slug=slug, description=description)
    SPORTS.append(sport)
    return sport


def list_sports() -> list[Sport]:
    return sorted(SPORTS, key=lambda sport: sport.name.lower())


def get_sport_by_slug(slug: str) -> Sport | None:
    return next((sport for sport in SPORTS if sport.slug == slug), None)


def get_sport_by_id(sport_id: int) -> Sport | None:
    return next((sport for sport in SPORTS if sport.id == sport_id), None)


def list_matches() -> list[Match]:
    return sorted(MATCHES, key=lambda match: match.updated_at, reverse=True)


def get_match_by_id(match_id: int) -> Match | None:
    return next((match for match in MATCHES if match.id == match_id), None)


def get_match_by_external_id(external_id: str) -> Match | None:
    return next((match for match in MATCHES if match.external_id == external_id), None)


def upsert_match(
    sport: Sport,
    fixture: dict[str, Any],
) -> Match:
    match = get_match_by_external_id(str(fixture.get("match_id") or ""))
    now = datetime.utcnow()
    if match is None:
        match = Match(
            id=_next_id("match"),
            sport=sport,
            external_id=str(fixture.get("match_id") or ""),
            home_team=str(fixture.get("home") or ""),
            away_team=str(fixture.get("away") or ""),
            start_time=fixture.get("start_time"),
            status="scheduled",
            home_odds=fixture.get("odds", {}).get("home") or fixture.get("odds", {}).get("1"),
            draw_odds=fixture.get("odds", {}).get("draw") or fixture.get("odds", {}).get("X") or fixture.get("odds", {}).get("N"),
            away_odds=fixture.get("odds", {}).get("away") or fixture.get("odds", {}).get("2"),
            match_metadata=dict(fixture.get("metadata") or {}),
            live_payload=dict(fixture.get("live_stats") or {}),
            created_at=now,
            updated_at=now,
        )
        MATCHES.append(match)
        sport.matches.append(match)
        return match

    match.home_team = str(fixture.get("home") or match.home_team)
    match.away_team = str(fixture.get("away") or match.away_team)
    match.start_time = fixture.get("start_time")
    match.home_odds = fixture.get("odds", {}).get("home") or fixture.get("odds", {}).get("1")
    match.draw_odds = fixture.get("odds", {}).get("draw") or fixture.get("odds", {}).get("X") or fixture.get("odds", {}).get("N")
    match.away_odds = fixture.get("odds", {}).get("away") or fixture.get("odds", {}).get("2")
    match.match_metadata = dict(fixture.get("metadata") or {})
    match.live_payload = dict(fixture.get("live_stats") or match.live_payload or {})
    match.updated_at = now
    return match


def list_predictions() -> list[Prediction]:
    return sorted(PREDICTIONS, key=lambda prediction: prediction.created_at, reverse=True)


def add_prediction(
    match: Match,
    model_name: str,
    payload: dict[str, Any],
) -> Prediction:
    raw_arguments = payload.get("key_arguments") or []
    if not isinstance(raw_arguments, list):
        raw_arguments = [str(raw_arguments)]

    confidence_score = payload.get("confidence_score", 0.0)
    try:
        confidence_score = float(confidence_score)
    except (TypeError, ValueError):
        confidence_score = 0.0

    prediction = Prediction(
        id=_next_id("prediction"),
        match=match,
        model_name=model_name,
        input_snapshot=dict(payload.get("input_snapshot") or {}),
        recommendation=str(payload.get("recommendation", "")),
        confidence_score=max(0.0, min(100.0, confidence_score)),
        value_edge=str(payload.get("value_edge", "+0.0% Value")),
        risk_level=str(payload.get("risk_level", "Modere")),
        key_arguments=[str(argument) for argument in raw_arguments[:3]],
        summary=str(payload.get("summary", "")),
        actual_result=payload.get("actual_result"),
        profit_loss=payload.get("profit_loss"),
    )

    edge_match = re.search(r"[-+]?\d+(?:\.\d+)?", prediction.value_edge)
    edge_value = float(edge_match.group(0)) if edge_match else 0.0
    prediction.input_snapshot["hot_value"] = edge_value > 5.0

    PREDICTIONS.append(prediction)
    match.predictions.append(prediction)
    return prediction

from __future__ import annotations

from difflib import SequenceMatcher
import re
import unicodedata
from typing import Any


def _normalize_name(value: str) -> str:
    normalized = unicodedata.normalize("NFKD", str(value or ""))
    ascii_only = normalized.encode("ascii", "ignore").decode("ascii")
    lowered = ascii_only.lower()
    cleaned = re.sub(r"[^a-z0-9\s]", " ", lowered)
    compact = re.sub(r"\s+", " ", cleaned).strip()
    return compact


def _similarity(left: str, right: str) -> float:
    if not left or not right:
        return 0.0
    return SequenceMatcher(None, left, right).ratio()


def _team_similarity(betika_home: str, betika_away: str, sofa_home: str, sofa_away: str) -> float:
    bh = _normalize_name(betika_home)
    ba = _normalize_name(betika_away)
    sh = _normalize_name(sofa_home)
    sa = _normalize_name(sofa_away)

    direct = (_similarity(bh, sh) + _similarity(ba, sa)) / 2.0
    swapped = (_similarity(bh, sa) + _similarity(ba, sh)) / 2.0
    return max(direct, swapped)


def find_best_sofascore_event(
    betika_match: dict[str, Any],
    sofascore_events: list[dict[str, Any]],
    minimum_score: float = 0.68,
) -> tuple[dict[str, Any] | None, float]:
    """
    Recherche l'événement Sofascore correspondant le mieux à un match Betika,
    en utilisant un algorithme de similarité sur les noms des équipes.

    Args:
        betika_match (dict): Données du match provenant de Betika.
        sofascore_events (list[dict]): Liste des événements Sofascore possibles.
        minimum_score (float): Seuil de similarité minimum pour valider une correspondance.

    Returns:
        tuple: (L'événement correspondant ou None, Le score de similarité)
    """
    betika_home = str(betika_match.get("home") or "")
    betika_away = str(betika_match.get("away") or "")
    best_event: dict[str, Any] | None = None
    best_score = 0.0

    for event in sofascore_events:
        sofa_home = str((event.get("homeTeam") or {}).get("name") or "")
        sofa_away = str((event.get("awayTeam") or {}).get("name") or "")
        score = _team_similarity(betika_home, betika_away, sofa_home, sofa_away)
        if score > best_score:
            best_score = score
            best_event = event

    if best_score < minimum_score:
        return None, best_score
    return best_event, best_score


def _event_score_for_team(event: dict[str, Any], team_id: int | None) -> tuple[int | None, int | None]:
    home_team = event.get("homeTeam") or {}
    away_team = event.get("awayTeam") or {}

    home_id = home_team.get("id")
    away_id = away_team.get("id")
    home_score = (event.get("homeScore") or {}).get("current")
    away_score = (event.get("awayScore") or {}).get("current")

    if team_id is None:
        return None, None

    if home_id == team_id:
        return _as_int(home_score), _as_int(away_score)
    if away_id == team_id:
        return _as_int(away_score), _as_int(home_score)
    return None, None


def _as_int(value: Any) -> int | None:
    try:
        if value is None:
            return None
        return int(value)
    except (TypeError, ValueError):
        return None


def summarize_recent_form(events: list[dict[str, Any]], team_id: int | None) -> dict[str, Any]:
    recent = list(events[:5])
    points = 0
    scored_values: list[int] = []
    processed = 0

    for event in recent:
        scored, conceded = _event_score_for_team(event, team_id)
        if scored is None or conceded is None:
            continue

        processed += 1
        scored_values.append(scored)
        if scored > conceded:
            points += 3
        elif scored == conceded:
            points += 1

    if processed == 0:
        return {
            "last_count": 0,
            "points": "Indisponible",
            "ppg": "Indisponible",
            "avg_scored": "Indisponible",
        }

    ppg = round(points / processed, 2)
    avg_scored = round(sum(scored_values) / processed, 2)
    return {
        "last_count": processed,
        "points": points,
        "ppg": ppg,
        "avg_scored": avg_scored,
    }


def summarize_h2h(events: list[dict[str, Any]], home_team_id: int | None, away_team_id: int | None) -> dict[str, Any]:
    sampled = list(events[:5])
    home_wins = 0
    away_wins = 0
    draws = 0
    over_25 = 0
    last_scores: list[str] = []
    processed = 0

    for event in sampled:
        home_id = (event.get("homeTeam") or {}).get("id")
        away_id = (event.get("awayTeam") or {}).get("id")
        home_score = _as_int((event.get("homeScore") or {}).get("current"))
        away_score = _as_int((event.get("awayScore") or {}).get("current"))
        if home_score is None or away_score is None:
            continue

        processed += 1
        if home_score + away_score >= 3:
            over_25 += 1

        mapped_home_score = home_score
        mapped_away_score = away_score
        if home_team_id is not None and away_team_id is not None:
            if home_id == away_team_id and away_id == home_team_id:
                mapped_home_score, mapped_away_score = away_score, home_score

        last_scores.append(f"{mapped_home_score}-{mapped_away_score}")

        if mapped_home_score > mapped_away_score:
            home_wins += 1
        elif mapped_home_score < mapped_away_score:
            away_wins += 1
        else:
            draws += 1

    if processed == 0:
        return {
            "last_5": "Indisponible",
            "over_25_rate": "Indisponible",
            "home_wins": "Indisponible",
            "away_wins": "Indisponible",
            "draws": "Indisponible",
        }

    return {
        "last_5": " | ".join(last_scores),
        "over_25_rate": round((over_25 / processed) * 100, 1),
        "home_wins": home_wins,
        "away_wins": away_wins,
        "draws": draws,
    }


def build_sofascore_enrichment(
    sport_slug: str,
    fixture: dict[str, Any],
    sofascore_events: list[dict[str, Any]],
    client,
    event_stats_cache: dict[int, dict[str, Any]],
    event_h2h_cache: dict[int, list[dict[str, Any]]],
    team_last_cache: dict[int, list[dict[str, Any]]],
) -> dict[str, Any] | None:
    """
    Construit un dictionnaire d'enrichissement de données en liant un match de bookmaker (Betika)
    avec les statistiques avancées de Sofascore (Forme récente, H2H, Stats live).

    Args:
        sport_slug (str): Slug du sport.
        fixture (dict): Données du match source (bookmaker).
        sofascore_events (list[dict]): Événements Sofascore pour la réconciliation.
        client: Instance de SofascoreClient.
        event_stats_cache (dict): Cache pour éviter de requêter plusieurs fois les stats d'un événement.
        event_h2h_cache (dict): Cache pour les historiques H2H.
        team_last_cache (dict): Cache pour les derniers matchs des équipes.

    Returns:
        dict | None: Dictionnaire enrichi avec les stats, H2H et forme récente, ou None si échec.
    """
    matched_event, match_score = find_best_sofascore_event(fixture, sofascore_events)
    if matched_event is None:
        return None

    event_id = _as_int(matched_event.get("id"))
    home_team = matched_event.get("homeTeam") or {}
    away_team = matched_event.get("awayTeam") or {}
    home_team_id = _as_int(home_team.get("id"))
    away_team_id = _as_int(away_team.get("id"))

    if event_id is None:
        return None

    if event_id not in event_stats_cache:
        # Instead of just getting stats which might be empty/groups, we fetch pregame form
        pregame_form = client.get_pregame_form(event_id)
        if pregame_form:
            event_stats_cache[event_id] = pregame_form
        else:
            event_stats_cache[event_id] = client.get_event_stats(event_id)
    if event_id not in event_h2h_cache:
        event_h2h_cache[event_id] = client.get_event_h2h(event_id)
    if home_team_id is not None and home_team_id not in team_last_cache:
        team_last_cache[home_team_id] = client.get_team_last_matches(home_team_id)
    if away_team_id is not None and away_team_id not in team_last_cache:
        team_last_cache[away_team_id] = client.get_team_last_matches(away_team_id)

    home_form = summarize_recent_form(team_last_cache.get(home_team_id, []), home_team_id)
    away_form = summarize_recent_form(team_last_cache.get(away_team_id, []), away_team_id)
    h2h_summary = summarize_h2h(event_h2h_cache.get(event_id, []), home_team_id, away_team_id)

    recent_form = {
        "home_ppg": home_form.get("ppg", "Indisponible"),
        "away_ppg": away_form.get("ppg", "Indisponible"),
        "home_avg_goals_or_sets": home_form.get("avg_scored", "Indisponible"),
        "away_avg_goals_or_sets": away_form.get("avg_scored", "Indisponible"),
        "home_points_last_5": home_form.get("points", "Indisponible"),
        "away_points_last_5": away_form.get("points", "Indisponible"),
    }

    return {
        "sport": sport_slug,
        "event_id": event_id,
        "matching_score": round(match_score, 3),
        "event": {
            "id": event_id,
            "home_team": home_team.get("name"),
            "away_team": away_team.get("name"),
            "status": matched_event.get("status") or {},
            "tournament": (matched_event.get("tournament") or {}).get("name"),
            "start_timestamp": matched_event.get("startTimestamp"),
            "score": {
                "home": (matched_event.get("homeScore") or {}).get("current"),
                "away": (matched_event.get("awayScore") or {}).get("current"),
            },
        },
        "h2h": h2h_summary,
        "recent_form": recent_form,
        "live_statistics": event_stats_cache.get(event_id, {}),
    }

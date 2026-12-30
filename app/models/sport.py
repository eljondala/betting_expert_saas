from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any


@dataclass(slots=True)
class Sport:
    id: int
    name: str
    slug: str
    description: str | None = None
    created_at: datetime = field(default_factory=datetime.utcnow)
    matches: list[Match] = field(default_factory=list, repr=False)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "slug": self.slug,
            "description": self.description,
        }


@dataclass(slots=True)
class Match:
    id: int
    sport: Sport
    external_id: str | None
    home_team: str
    away_team: str
    start_time: datetime | None = None
    status: str = "scheduled"
    home_odds: float | None = None
    draw_odds: float | None = None
    away_odds: float | None = None
    match_metadata: dict[str, Any] = field(default_factory=dict)
    live_payload: dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)
    predictions: list[Prediction] = field(default_factory=list, repr=False)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "sport": self.sport.slug if self.sport else None,
            "external_id": self.external_id,
            "home_team": self.home_team,
            "away_team": self.away_team,
            "start_time": self.start_time.isoformat() if self.start_time else None,
            "status": self.status,
            "odds": {
                "home": self.home_odds,
                "draw": self.draw_odds,
                "away": self.away_odds,
            },
            "metadata": self.match_metadata or {},
            "live_payload": self.live_payload or {},
        }


@dataclass(slots=True)
class Prediction:
    id: int
    match: Match
    model_name: str
    input_snapshot: dict[str, Any] = field(default_factory=dict)
    recommendation: str = ""
    confidence_score: float = 0.0
    value_edge: str = "+0.0% Value"
    risk_level: str = "Modere"
    key_arguments: list[str] = field(default_factory=list)
    summary: str = ""
    actual_result: str | None = None
    profit_loss: float | None = None
    created_at: datetime = field(default_factory=datetime.utcnow)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "match_id": self.match.id,
            "model_name": self.model_name,
            "input_snapshot": self.input_snapshot or {},
            "recommendation": self.recommendation,
            "confidence_score": self.confidence_score,
            "value_edge": self.value_edge,
            "risk_level": self.risk_level,
            "key_arguments": self.key_arguments,
            "summary": self.summary,
            "actual_result": self.actual_result,
            "profit_loss": self.profit_loss,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }

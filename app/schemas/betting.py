from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any


def _normalize_odds(value: Any) -> dict[str, float]:
    if isinstance(value, dict):
        return {str(key): float(amount) for key, amount in value.items() if isinstance(amount, (int, float, str))}
    return dict(value or {})


@dataclass(slots=True)
class FixtureData:
    match_id: str
    home: str
    away: str
    odds: dict[str, float] = field(default_factory=dict)
    start_time: datetime | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_payload(cls, payload: dict[str, Any]) -> "FixtureData":
        return cls(
            match_id=str(payload.get("match_id", "")),
            home=str(payload.get("home", "")),
            away=str(payload.get("away", "")),
            odds=_normalize_odds(payload.get("odds")),
            start_time=payload.get("start_time"),
            metadata=dict(payload.get("metadata") or {}),
        )


@dataclass(slots=True)
class LiveStatsData:
    match_id: str
    payload: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {"match_id": self.match_id, "payload": self.payload}


@dataclass(slots=True)
class BettingAnalysis:
    recommendation: str = ""
    value_edge: str = "+0.0% Value"
    confidence_score: float = 0.0
    risk_level: str = "Modere"
    key_arguments: list[str] = field(default_factory=list)
    summary: str = ""

    @classmethod
    def from_payload(cls, payload: dict[str, Any]) -> "BettingAnalysis":
        confidence_score = payload.get("confidence_score", 0.0)
        try:
            confidence_score = max(0.0, min(100.0, float(confidence_score)))
        except (TypeError, ValueError):
            confidence_score = 0.0

        raw_arguments = payload.get("key_arguments") or []
        if not isinstance(raw_arguments, list):
            raw_arguments = [str(raw_arguments)]
        key_arguments = [str(argument).strip() for argument in raw_arguments if str(argument).strip()]

        return cls(
            recommendation=str(payload.get("recommendation", "")),
            value_edge=str(payload.get("value_edge", "+0.0% Value")),
            confidence_score=confidence_score,
            risk_level=str(payload.get("risk_level", "Modere")),
            key_arguments=key_arguments[:3],
            summary=str(payload.get("summary", "")),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "recommendation": self.recommendation,
            "value_edge": self.value_edge,
            "confidence_score": self.confidence_score,
            "risk_level": self.risk_level,
            "key_arguments": self.key_arguments,
            "summary": self.summary,
        }

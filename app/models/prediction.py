from __future__ import annotations

from datetime import datetime

from app.extensions import db


class Prediction(db.Model):
    """
    Modèle SQLAlchemy représentant une prédiction générée par l'IA (ex: Gemini) pour un match spécifique.
    Stocke les probabilités estimées, la recommandation, le niveau de confiance et les conseils de gestion des risques.
    """
    __tablename__ = "predictions"

    id = db.Column(db.Integer, primary_key=True)
    match_id = db.Column(db.Integer, db.ForeignKey("matches.id"), nullable=False, index=True)
    model_name = db.Column(db.String(120), nullable=False)
    input_snapshot = db.Column(db.JSON, nullable=False, default=dict)
    estimated_probabilities = db.Column(db.JSON, nullable=False, default=dict)
    value_detected = db.Column(db.Boolean, nullable=False, default=False)
    recommendation = db.Column(db.Text, nullable=False)
    confidence_score = db.Column(db.Float, nullable=False, default=0.0)
    risk_management_advice = db.Column(db.Text, nullable=False)
    actual_result = db.Column(db.String(40), nullable=True)
    profit_loss = db.Column(db.Float, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    match = db.relationship("Match", back_populates="predictions")

    def to_dict(self) -> dict:
        """
        Convertit l'objet Prediction en dictionnaire pour la sérialisation JSON.
        
        Returns:
            dict: Les données de la prédiction sérialisées.
        """
        return {
            "id": self.id,
            "match_id": self.match_id,
            "model_name": self.model_name,
            "input_snapshot": self.input_snapshot or {},
            "estimated_probabilities": self.estimated_probabilities or {},
            "value_detected": self.value_detected,
            "recommendation": self.recommendation,
            "confidence_score": self.confidence_score,
            "risk_management_advice": self.risk_management_advice,
            "actual_result": self.actual_result,
            "profit_loss": self.profit_loss,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }

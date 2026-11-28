from datetime import datetime, timezone
from extensions import db


def utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)


class RecommendationHistory(db.Model):
    __tablename__ = "recommendation_history"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    module_type = db.Column(db.String(40), nullable=False)
    location_name = db.Column(db.String(160), nullable=False)
    latitude = db.Column(db.Numeric(10, 6), nullable=False)
    longitude = db.Column(db.Numeric(10, 6), nullable=False)
    environmental_snapshot = db.Column(db.JSON, nullable=True)
    recommendations_payload = db.Column(db.JSON, nullable=False)
    source_model = db.Column(db.String(80), nullable=False, default="gemini-3.1-flash-lite")
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "module_type": self.module_type,
            "location_name": self.location_name,
            "latitude": float(self.latitude),
            "longitude": float(self.longitude),
            "environmental_snapshot": self.environmental_snapshot or {},
            "recommendations_payload": self.recommendations_payload,
            "source_model": self.source_model,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class ChatHistory(db.Model):
    __tablename__ = "chat_history"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    session_id = db.Column(db.String(64), nullable=False, index=True)
    role = db.Column(db.String(20), nullable=False)
    message = db.Column(db.Text, nullable=False)
    context_snapshot = db.Column(db.JSON, nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "session_id": self.session_id,
            "role": self.role,
            "message": self.message,
            "context_snapshot": self.context_snapshot or {},
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class PollutionAlert(db.Model):
    __tablename__ = "pollution_alerts"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    location_name = db.Column(db.String(160), nullable=False)
    latitude = db.Column(db.Numeric(10, 6), nullable=False)
    longitude = db.Column(db.Numeric(10, 6), nullable=False)
    aqi_value = db.Column(db.Integer, nullable=False)
    aqi_standard = db.Column(db.String(30), nullable=False, default="us_aqi")
    severity_level = db.Column(db.String(50), nullable=False)
    advisory_message = db.Column(db.Text, nullable=False)
    is_read = db.Column(db.Boolean, nullable=False, default=False)
    triggered_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "location_name": self.location_name,
            "latitude": float(self.latitude),
            "longitude": float(self.longitude),
            "aqi_value": self.aqi_value,
            "aqi_standard": self.aqi_standard,
            "severity_level": self.severity_level,
            "advisory_message": self.advisory_message,
            "is_read": bool(self.is_read),
            "triggered_at": self.triggered_at.isoformat() if self.triggered_at else None,
        }

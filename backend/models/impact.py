from datetime import datetime, date, timezone
from extensions import db


def utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)


class DailyActivity(db.Model):
    __tablename__ = "daily_activities"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    family_member_id = db.Column(db.Integer, db.ForeignKey("family_members.id", ondelete="SET NULL"), nullable=True)
    activity_date = db.Column(db.Date, nullable=False, default=date.today, index=True)
    category = db.Column(db.String(40), nullable=False)
    title = db.Column(db.String(180), nullable=False)
    transport_mode = db.Column(db.String(60), nullable=True)
    replaced_mode = db.Column(db.String(60), nullable=True)
    distance_km = db.Column(db.Numeric(8, 2), nullable=False, default=0.0)
    estimated_co2_saved_kg = db.Column(db.Numeric(10, 4), nullable=False, default=0.0)
    notes = db.Column(db.String(255), nullable=True)
    completed = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "family_member_id": self.family_member_id,
            "activity_date": self.activity_date.isoformat() if self.activity_date else None,
            "category": self.category,
            "title": self.title,
            "transport_mode": self.transport_mode,
            "replaced_mode": self.replaced_mode,
            "distance_km": float(self.distance_km or 0),
            "estimated_co2_saved_kg": float(self.estimated_co2_saved_kg or 0),
            "notes": self.notes or "",
            "completed": bool(self.completed),
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class ImpactRecord(db.Model):
    __tablename__ = "impact_records"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    period_type = db.Column(db.String(20), nullable=False)
    period_start = db.Column(db.Date, nullable=False)
    actions_completed = db.Column(db.Integer, nullable=False, default=0)
    public_transport_trips = db.Column(db.Integer, nullable=False, default=0)
    carpool_trips = db.Column(db.Integer, nullable=False, default=0)
    active_travel_trips = db.Column(db.Integer, nullable=False, default=0)
    energy_saving_actions = db.Column(db.Integer, nullable=False, default=0)
    total_co2_saved_kg = db.Column(db.Numeric(12, 4), nullable=False, default=0.0)
    badges_earned = db.Column(db.JSON, nullable=True)
    updated_at = db.Column(db.DateTime, nullable=False, default=utcnow, onupdate=utcnow)

    __table_args__ = (
        db.UniqueConstraint("user_id", "period_type", "period_start", name="uq_impact_user_period"),
    )

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "period_type": self.period_type,
            "period_start": self.period_start.isoformat() if self.period_start else None,
            "actions_completed": self.actions_completed,
            "public_transport_trips": self.public_transport_trips,
            "carpool_trips": self.carpool_trips,
            "active_travel_trips": self.active_travel_trips,
            "energy_saving_actions": self.energy_saving_actions,
            "total_co2_saved_kg": float(self.total_co2_saved_kg or 0),
            "badges_earned": self.badges_earned or [],
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }

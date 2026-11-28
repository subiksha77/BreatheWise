from datetime import datetime, timezone
from werkzeug.security import generate_password_hash, check_password_hash
from extensions import db


def utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(180), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    city = db.Column(db.String(120), nullable=True)
    latitude = db.Column(db.Numeric(10, 6), nullable=True)
    longitude = db.Column(db.Numeric(10, 6), nullable=True)
    preferred_transport = db.Column(db.String(60), nullable=False, default="public_transit")
    occupation = db.Column(db.String(120), nullable=True)
    lifestyle_preferences = db.Column(db.JSON, nullable=True)
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=utcnow, onupdate=utcnow)

    family_members = db.relationship("FamilyMember", backref="user", cascade="all, delete-orphan", lazy=True)
    preferences = db.relationship("UserPreference", backref="user", uselist=False, cascade="all, delete-orphan", lazy=True)
    saved_locations = db.relationship("SavedLocation", backref="user", cascade="all, delete-orphan", lazy=True)

    def set_password(self, raw_password: str) -> None:
        self.password_hash = generate_password_hash(raw_password)

    def check_password(self, raw_password: str) -> bool:
        return check_password_hash(self.password_hash, raw_password)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "email": self.email,
            "city": self.city,
            "latitude": float(self.latitude) if self.latitude is not None else None,
            "longitude": float(self.longitude) if self.longitude is not None else None,
            "preferred_transport": self.preferred_transport,
            "occupation": self.occupation,
            "lifestyle_preferences": self.lifestyle_preferences or {},
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class FamilyMember(db.Model):
    __tablename__ = "family_members"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    name = db.Column(db.String(100), nullable=False)
    age_group = db.Column(db.String(30), nullable=False, default="adult")
    activity_level = db.Column(db.String(30), nullable=False, default="moderate")
    sensitivity_category = db.Column(db.String(40), nullable=False, default="none")
    notes = db.Column(db.String(255), nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=utcnow, onupdate=utcnow)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "name": self.name,
            "age_group": self.age_group,
            "activity_level": self.activity_level,
            "sensitivity_category": self.sensitivity_category,
            "notes": self.notes or "",
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class UserPreference(db.Model):
    __tablename__ = "user_preferences"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    theme = db.Column(db.String(20), nullable=False, default="light")
    aqi_standard = db.Column(db.String(30), nullable=False, default="us_aqi")
    temperature_unit = db.Column(db.String(20), nullable=False, default="celsius")
    alert_threshold_aqi = db.Column(db.Integer, nullable=False, default=101)
    email_alerts = db.Column(db.Boolean, nullable=False, default=False)
    work_schedule = db.Column(db.String(120), nullable=True, default="09:00 - 18:00")
    school_schedule = db.Column(db.String(120), nullable=True, default="08:30 - 15:30")
    indoor_purifier_available = db.Column(db.Boolean, nullable=False, default=False)
    home_ventilation_type = db.Column(db.String(80), nullable=False, default="natural_windows")
    updated_at = db.Column(db.DateTime, nullable=False, default=utcnow, onupdate=utcnow)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "theme": self.theme,
            "aqi_standard": self.aqi_standard,
            "temperature_unit": self.temperature_unit,
            "alert_threshold_aqi": self.alert_threshold_aqi,
            "email_alerts": bool(self.email_alerts),
            "work_schedule": self.work_schedule or "",
            "school_schedule": self.school_schedule or "",
            "indoor_purifier_available": bool(self.indoor_purifier_available),
            "home_ventilation_type": self.home_ventilation_type,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class SavedLocation(db.Model):
    __tablename__ = "saved_locations"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    label = db.Column(db.String(100), nullable=False)
    city = db.Column(db.String(120), nullable=False)
    region = db.Column(db.String(120), nullable=True)
    country = db.Column(db.String(120), nullable=True)
    latitude = db.Column(db.Numeric(10, 6), nullable=False)
    longitude = db.Column(db.Numeric(10, 6), nullable=False)
    is_default = db.Column(db.Boolean, nullable=False, default=False)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "label": self.label,
            "city": self.city,
            "region": self.region or "",
            "country": self.country or "",
            "latitude": float(self.latitude),
            "longitude": float(self.longitude),
            "is_default": bool(self.is_default),
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }

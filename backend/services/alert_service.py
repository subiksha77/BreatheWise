from datetime import datetime, timedelta, timezone
from extensions import db
from models import PollutionAlert, UserPreference
from utils import classify_us_aqi


class AlertService:
    @staticmethod
    def evaluate_and_record_alert(user_id: int, location_name: str, lat: float, lon: float, env_data: dict) -> dict:
        aq = env_data.get("air_quality") or {}
        if not aq.get("available"):
            return {"triggered": False, "alert": None}

        current = aq.get("current") or {}
        us_aqi = current.get("us_aqi")
        if us_aqi is None:
            return {"triggered": False, "alert": None}

        pref = UserPreference.query.filter_by(user_id=user_id).first()
        threshold = pref.alert_threshold_aqi if pref else 101

        if int(us_aqi) < threshold:
            return {"triggered": False, "alert": None}

        cutoff = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(hours=3)
        recent = (
            PollutionAlert.query.filter(
                PollutionAlert.user_id == user_id,
                PollutionAlert.location_name == location_name,
                PollutionAlert.triggered_at >= cutoff,
            )
            .first()
        )
        if recent:
            return {"triggered": False, "alert": recent.to_dict(), "deduplicated": True}

        classification = classify_us_aqi(us_aqi)
        alert = PollutionAlert(
            user_id=user_id,
            location_name=location_name,
            latitude=lat,
            longitude=lon,
            aqi_value=int(round(us_aqi)),
            aqi_standard="us_aqi",
            severity_level=classification["level"],
            advisory_message=(
                f"US AQI reached {int(round(us_aqi))} ({classification['level']}) in {location_name}, "
                f"exceeding your alert threshold of {threshold}. {classification['guidance']}"
            ),
            is_read=False,
        )
        db.session.add(alert)
        db.session.commit()
        return {"triggered": True, "alert": alert.to_dict()}

    @staticmethod
    def list_alerts(user_id: int) -> list:
        alerts = (
            PollutionAlert.query.filter_by(user_id=user_id)
            .order_by(PollutionAlert.triggered_at.desc())
            .limit(25)
            .all()
        )
        return [a.to_dict() for a in alerts]

    @staticmethod
    def mark_read(user_id: int, alert_id: int) -> bool:
        alert = PollutionAlert.query.filter_by(id=alert_id, user_id=user_id).first()
        if not alert:
            return False
        alert.is_read = True
        db.session.commit()
        return True

from typing import Optional, Tuple
from extensions import db
from models import User, UserPreference, FamilyMember, SavedLocation
from utils import validate_email, validate_password, validate_coordinates, sanitize_text, validate_enum


ALLOWED_TRANSPORTS = {
    "public_transit",
    "carpool",
    "walking",
    "cycling",
    "two_wheeler",
    "personal_car_petrol",
    "personal_car_diesel",
    "electric_vehicle",
    "work_from_home",
}

ALLOWED_AGE_GROUPS = {"infant_toddler", "child", "teen", "adult", "older_adult"}
ALLOWED_ACTIVITY_LEVELS = {"low", "moderate", "high", "outdoor_worker"}
ALLOWED_SENSITIVITIES = {
    "none",
    "general_air_sensitivity",
    "outdoor_exercise_caution",
    "heat_cold_caution",
}


class AuthService:
    @staticmethod
    def register_user(payload: dict) -> Tuple[Optional[dict], Optional[str], int]:
        name = sanitize_text(payload.get("name"), max_length=120)
        if len(name) < 2:
            return None, "Name must be at least 2 characters.", 400

        ok_email, email_or_err = validate_email(payload.get("email"))
        if not ok_email:
            return None, email_or_err, 400

        ok_pw, pw_err = validate_password(payload.get("password"))
        if not ok_pw:
            return None, pw_err, 400

        if User.query.filter_by(email=email_or_err).first():
            return None, "An account with this email already exists.", 409

        city = sanitize_text(payload.get("city"), max_length=120)
        if len(city) < 2:
            return None, "Select a city from the location search results.", 400
        lat = payload.get("latitude")
        lon = payload.get("longitude")
        if lat is None or lon is None or lat == "" or lon == "":
            return None, "Select a geocoded city before creating your account.", 400
        ok_coords, coords, coord_err = validate_coordinates(lat, lon)
        if not ok_coords:
            return None, coord_err, 400
        lat, lon = coords

        preferred_transport = sanitize_text(payload.get("preferred_transport"), max_length=60) or "public_transit"
        if preferred_transport not in ALLOWED_TRANSPORTS:
            preferred_transport = "public_transit"

        occupation = sanitize_text(payload.get("occupation"), max_length=120)
        lifestyle = payload.get("lifestyle_preferences")
        if not isinstance(lifestyle, dict):
            lifestyle = {}

        user = User(
            name=name,
            email=email_or_err,
            city=city,
            latitude=lat,
            longitude=lon,
            preferred_transport=preferred_transport,
            occupation=occupation,
            lifestyle_preferences=lifestyle,
        )
        user.set_password(payload["password"])
        db.session.add(user)
        db.session.flush()

        pref = UserPreference(user_id=user.id)
        db.session.add(pref)

        saved = SavedLocation(
            user_id=user.id,
            label=city,
            city=city,
            latitude=lat,
            longitude=lon,
            is_default=True,
        )
        db.session.add(saved)

        db.session.commit()
        return {"user": user.to_dict(), "preferences": pref.to_dict()}, None, 201

    @staticmethod
    def authenticate_user(email: str, password: str) -> Tuple[Optional[User], Optional[str], int]:
        ok_email, email_or_err = validate_email(email)
        if not ok_email:
            return None, email_or_err, 400
        if not password:
            return None, "Password is required.", 400

        user = User.query.filter_by(email=email_or_err).first()
        if not user or not user.check_password(password):
            return None, "Invalid email or password.", 401
        if not user.is_active:
            return None, "Account is deactivated.", 403
        return user, None, 200

    @staticmethod
    def get_full_profile(user_id: int) -> Optional[dict]:
        user = db.session.get(User, user_id)
        if not user:
            return None
        pref = UserPreference.query.filter_by(user_id=user_id).first()
        if not pref:
            pref = UserPreference(user_id=user_id)
            db.session.add(pref)
            db.session.commit()
        family = FamilyMember.query.filter_by(user_id=user_id).order_by(FamilyMember.created_at.asc()).all()
        locations = SavedLocation.query.filter_by(user_id=user_id).order_by(SavedLocation.is_default.desc(), SavedLocation.created_at.desc()).all()
        return {
            "user": user.to_dict(),
            "preferences": pref.to_dict(),
            "family_members": [m.to_dict() for m in family],
            "saved_locations": [loc.to_dict() for loc in locations],
        }

    @staticmethod
    def update_profile(user_id: int, payload: dict) -> Tuple[Optional[dict], Optional[str], int]:
        user = db.session.get(User, user_id)
        if not user:
            return None, "User not found.", 404

        if "name" in payload:
            name = sanitize_text(payload["name"], max_length=120)
            if len(name) < 2:
                return None, "Name must be at least 2 characters.", 400
            user.name = name

        if "city" in payload:
            city = sanitize_text(payload["city"], max_length=120)
            if city:
                user.city = city

        if "latitude" in payload and "longitude" in payload:
            if payload["latitude"] is not None and payload["longitude"] is not None:
                ok_coords, coords, coord_err = validate_coordinates(payload["latitude"], payload["longitude"])
                if not ok_coords:
                    return None, coord_err, 400
                user.latitude, user.longitude = coords

        if "preferred_transport" in payload:
            transport = sanitize_text(payload["preferred_transport"], max_length=60)
            ok_t, t_err = validate_enum(transport, ALLOWED_TRANSPORTS, "preferred_transport")
            if not ok_t:
                return None, t_err, 400
            user.preferred_transport = transport

        if "occupation" in payload:
            user.occupation = sanitize_text(payload["occupation"], max_length=120)

        if "lifestyle_preferences" in payload and isinstance(payload["lifestyle_preferences"], dict):
            user.lifestyle_preferences = payload["lifestyle_preferences"]

        pref = UserPreference.query.filter_by(user_id=user_id).first()
        if not pref:
            pref = UserPreference(user_id=user_id)
            db.session.add(pref)

        pref_data = payload.get("preferences", {})
        if isinstance(pref_data, dict):
            if pref_data.get("theme") in {"light", "dark"}:
                pref.theme = pref_data["theme"]
            if pref_data.get("aqi_standard") in {"us_aqi", "european_aqi"}:
                pref.aqi_standard = pref_data["aqi_standard"]
            if pref_data.get("temperature_unit") in {"celsius", "fahrenheit"}:
                pref.temperature_unit = pref_data["temperature_unit"]
            if "alert_threshold_aqi" in pref_data:
                try:
                    threshold = int(pref_data["alert_threshold_aqi"])
                    if 25 <= threshold <= 400:
                        pref.alert_threshold_aqi = threshold
                except (TypeError, ValueError):
                    return None, "alert_threshold_aqi must be an integer between 25 and 400.", 400
            if "email_alerts" in pref_data:
                pref.email_alerts = bool(pref_data["email_alerts"])
            if "work_schedule" in pref_data:
                pref.work_schedule = sanitize_text(pref_data["work_schedule"], max_length=120)
            if "school_schedule" in pref_data:
                pref.school_schedule = sanitize_text(pref_data["school_schedule"], max_length=120)
            if "indoor_purifier_available" in pref_data:
                pref.indoor_purifier_available = bool(pref_data["indoor_purifier_available"])
            if "home_ventilation_type" in pref_data:
                pref.home_ventilation_type = sanitize_text(pref_data["home_ventilation_type"], max_length=80)

        db.session.commit()
        return {"user": user.to_dict(), "preferences": pref.to_dict()}, None, 200

    @staticmethod
    def add_family_member(user_id: int, payload: dict) -> Tuple[Optional[dict], Optional[str], int]:
        name = sanitize_text(payload.get("name"), max_length=100)
        if len(name) < 1:
            return None, "Family member name is required.", 400

        age_group = payload.get("age_group", "adult")
        ok_age, age_err = validate_enum(age_group, ALLOWED_AGE_GROUPS, "age_group")
        if not ok_age:
            return None, age_err, 400

        activity_level = payload.get("activity_level", "moderate")
        ok_act, act_err = validate_enum(activity_level, ALLOWED_ACTIVITY_LEVELS, "activity_level")
        if not ok_act:
            return None, act_err, 400

        sensitivity = payload.get("sensitivity_category", "none")
        ok_sens, sens_err = validate_enum(sensitivity, ALLOWED_SENSITIVITIES, "sensitivity_category")
        if not ok_sens:
            return None, sens_err, 400

        member = FamilyMember(
            user_id=user_id,
            name=name,
            age_group=age_group,
            activity_level=activity_level,
            sensitivity_category=sensitivity,
            notes=sanitize_text(payload.get("notes"), max_length=255),
        )
        db.session.add(member)
        db.session.commit()
        return member.to_dict(), None, 201

    @staticmethod
    def update_family_member(user_id: int, member_id: int, payload: dict) -> Tuple[Optional[dict], Optional[str], int]:
        member = FamilyMember.query.filter_by(id=member_id, user_id=user_id).first()
        if not member:
            return None, "Family member not found.", 404

        if "name" in payload:
            name = sanitize_text(payload["name"], max_length=100)
            if not name:
                return None, "Name cannot be empty.", 400
            member.name = name

        if "age_group" in payload:
            ok, err = validate_enum(payload["age_group"], ALLOWED_AGE_GROUPS, "age_group")
            if not ok:
                return None, err, 400
            member.age_group = payload["age_group"]

        if "activity_level" in payload:
            ok, err = validate_enum(payload["activity_level"], ALLOWED_ACTIVITY_LEVELS, "activity_level")
            if not ok:
                return None, err, 400
            member.activity_level = payload["activity_level"]

        if "sensitivity_category" in payload:
            ok, err = validate_enum(payload["sensitivity_category"], ALLOWED_SENSITIVITIES, "sensitivity_category")
            if not ok:
                return None, err, 400
            member.sensitivity_category = payload["sensitivity_category"]

        if "notes" in payload:
            member.notes = sanitize_text(payload["notes"], max_length=255)

        db.session.commit()
        return member.to_dict(), None, 200

    @staticmethod
    def delete_family_member(user_id: int, member_id: int) -> Tuple[bool, Optional[str], int]:
        member = FamilyMember.query.filter_by(id=member_id, user_id=user_id).first()
        if not member:
            return False, "Family member not found.", 404
        db.session.delete(member)
        db.session.commit()
        return True, None, 200

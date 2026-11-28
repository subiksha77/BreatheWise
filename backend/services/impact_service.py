from datetime import date, timedelta
import math
from typing import Tuple, Optional
from sqlalchemy import func
from extensions import db
from models import DailyActivity, ImpactRecord, FamilyMember
from utils import (
    calculate_transport_co2_savings,
    calculate_energy_co2_savings,
    ENERGY_ACTION_SAVINGS_KG,
    TRANSPORT_FACTORS_KG_PER_KM,
    sanitize_text,
    validate_enum,
)

ALLOWED_CATEGORIES = {"public_transport", "carpool", "active_travel", "energy_saving", "indoor_air", "other"}


def compute_badges(all_time_stats: dict) -> list:
    badges = []
    actions = all_time_stats["actions_completed"]
    co2 = all_time_stats["total_co2_saved_kg"]
    transit = all_time_stats["public_transport_trips"]
    carpool = all_time_stats["carpool_trips"]
    active = all_time_stats["active_travel_trips"]
    energy = all_time_stats["energy_saving_actions"]

    if actions >= 1:
        badges.append({"id": "first_step", "name": "Clean Air Starter", "description": "Logged your first sustainable action."})
    if transit >= 5:
        badges.append({"id": "transit_champion", "name": "Transit Champion", "description": "Completed 5+ public transportation trips."})
    if carpool >= 3:
        badges.append({"id": "carpool_connector", "name": "Carpool Connector", "description": "Shared 3+ carpool rides."})
    if active >= 5:
        badges.append({"id": "active_commuter", "name": "Active Commuter", "description": "Completed 5+ walking or cycling trips."})
    if energy >= 5:
        badges.append({"id": "energy_saver", "name": "Home Energy Saver", "description": "Logged 5+ electricity-saving habits."})
    if co2 >= 10.0:
        badges.append({"id": "co2_10kg", "name": "10 kg CO2e Avoided", "description": "Estimated 10+ kg CO2e saved through personal choices."})
    if co2 >= 50.0:
        badges.append({"id": "co2_50kg", "name": "50 kg CO2e Milestone", "description": "Estimated 50+ kg CO2e avoided."})
    return badges


class ImpactService:
    @staticmethod
    def log_activity(user_id: int, payload: dict) -> Tuple[Optional[dict], Optional[str], int]:
        category = payload.get("category", "public_transport")
        ok_cat, cat_err = validate_enum(category, ALLOWED_CATEGORIES, "category")
        if not ok_cat:
            return None, cat_err, 400

        title = sanitize_text(payload.get("title"), max_length=180)
        if not title:
            return None, "Activity title is required.", 400

        activity_date = date.today()
        if payload.get("activity_date"):
            try:
                activity_date = date.fromisoformat(str(payload["activity_date"]))
            except ValueError:
                return None, "activity_date must be YYYY-MM-DD.", 400

        family_member_id = payload.get("family_member_id")
        if family_member_id is not None and family_member_id != "":
            try:
                family_member_id = int(family_member_id)
            except (TypeError, ValueError):
                return None, "family_member_id must be a valid profile ID.", 400
            member = FamilyMember.query.filter_by(id=family_member_id, user_id=user_id).first()
            if not member:
                return None, "Selected family member not found.", 404
            family_member_id = member.id
        else:
            family_member_id = None

        try:
            distance_km = float(payload.get("distance_km") or 0)
        except (TypeError, ValueError):
            return None, "distance_km must be numeric.", 400
        if not math.isfinite(distance_km) or distance_km < 0 or distance_km > 2000:
            return None, "distance_km must be between 0 and 2000.", 400

        transport_mode = sanitize_text(payload.get("transport_mode"), max_length=60) or None
        replaced_mode = sanitize_text(payload.get("replaced_mode"), max_length=60) or "petrol_car_solo"

        co2_saved = 0.0
        if category in {"public_transport", "carpool", "active_travel"} and distance_km > 0:
            if transport_mode and transport_mode not in TRANSPORT_FACTORS_KG_PER_KM:
                return None, "Invalid transport_mode selected.", 400
            if replaced_mode not in TRANSPORT_FACTORS_KG_PER_KM:
                return None, "Invalid replaced_mode selected.", 400
            default_mode = {
                "public_transport": "public_bus",
                "carpool": "carpool_2",
                "active_travel": "bicycle",
            }.get(category, "public_bus")
            calc = calculate_transport_co2_savings(
                distance_km,
                baseline_mode=replaced_mode,
                chosen_mode=transport_mode or default_mode,
            )
            co2_saved = calc["estimated_co2_saved_kg"]
        elif category == "other" and transport_mode in TRANSPORT_FACTORS_KG_PER_KM and distance_km > 0:
            if replaced_mode not in TRANSPORT_FACTORS_KG_PER_KM:
                return None, "Invalid replaced_mode selected.", 400
            calc = calculate_transport_co2_savings(
                distance_km,
                baseline_mode=replaced_mode,
                chosen_mode=transport_mode,
            )
            co2_saved = calc["estimated_co2_saved_kg"]
        elif category == "energy_saving":
            energy_key = sanitize_text(payload.get("energy_action_key"), max_length=60)
            if energy_key not in ENERGY_ACTION_SAVINGS_KG:
                return None, "A supported energy_action_key is required for energy-saving activities.", 400
            calc = calculate_energy_co2_savings(energy_key)
            co2_saved = calc["estimated_co2_saved_kg"]

        activity = DailyActivity(
            user_id=user_id,
            family_member_id=family_member_id,
            activity_date=activity_date,
            category=category,
            title=title,
            transport_mode=transport_mode,
            replaced_mode=replaced_mode if category in {"public_transport", "carpool", "active_travel"} or (category == "other" and transport_mode in TRANSPORT_FACTORS_KG_PER_KM) else None,
            distance_km=round(distance_km, 2),
            estimated_co2_saved_kg=round(co2_saved, 4),
            notes=sanitize_text(payload.get("notes"), max_length=255),
            completed=bool(payload.get("completed", True)),
        )
        db.session.add(activity)
        db.session.commit()

        ImpactService.refresh_impact_records(user_id)
        return activity.to_dict(), None, 201

    @staticmethod
    def delete_activity(user_id: int, activity_id: int) -> Tuple[bool, Optional[str], int]:
        act = DailyActivity.query.filter_by(id=activity_id, user_id=user_id).first()
        if not act:
            return False, "Activity not found.", 404
        db.session.delete(act)
        db.session.commit()
        ImpactService.refresh_impact_records(user_id)
        return True, None, 200

    @staticmethod
    def _aggregate_since(user_id: int, start_date: Optional[date] = None) -> dict:
        query = DailyActivity.query.filter_by(user_id=user_id, completed=True)
        if start_date:
            query = query.filter(DailyActivity.activity_date >= start_date)
        rows = query.all()

        stats = {
            "actions_completed": len(rows),
            "public_transport_trips": sum(1 for r in rows if r.category == "public_transport"),
            "carpool_trips": sum(1 for r in rows if r.category == "carpool"),
            "active_travel_trips": sum(1 for r in rows if r.category == "active_travel"),
            "energy_saving_actions": sum(1 for r in rows if r.category == "energy_saving"),
            "total_distance_km": round(sum(float(r.distance_km or 0) for r in rows), 2),
            "total_co2_saved_kg": round(sum(float(r.estimated_co2_saved_kg or 0) for r in rows), 3),
        }
        return stats

    @staticmethod
    def refresh_impact_records(user_id: int) -> None:
        today = date.today()
        week_start = today - timedelta(days=today.weekday())
        month_start = today.replace(day=1)

        all_stats = ImpactService._aggregate_since(user_id, None)
        badges = compute_badges(all_stats)

        periods = [
            ("weekly", week_start, ImpactService._aggregate_since(user_id, week_start)),
            ("monthly", month_start, ImpactService._aggregate_since(user_id, month_start)),
            ("all_time", date(2020, 1, 1), all_stats),
        ]

        for p_type, p_start, p_stats in periods:
            rec = ImpactRecord.query.filter_by(
                user_id=user_id, period_type=p_type, period_start=p_start
            ).first()
            if not rec:
                rec = ImpactRecord(user_id=user_id, period_type=p_type, period_start=p_start)
                db.session.add(rec)
            rec.actions_completed = p_stats["actions_completed"]
            rec.public_transport_trips = p_stats["public_transport_trips"]
            rec.carpool_trips = p_stats["carpool_trips"]
            rec.active_travel_trips = p_stats["active_travel_trips"]
            rec.energy_saving_actions = p_stats["energy_saving_actions"]
            rec.total_co2_saved_kg = p_stats["total_co2_saved_kg"]
            rec.badges_earned = badges

        db.session.commit()

    @staticmethod
    def get_dashboard_summary(user_id: int) -> dict:
        today = date.today()
        week_start = today - timedelta(days=today.weekday())
        month_start = today.replace(day=1)

        weekly = ImpactService._aggregate_since(user_id, week_start)
        monthly = ImpactService._aggregate_since(user_id, month_start)
        all_time = ImpactService._aggregate_since(user_id, None)
        badges = compute_badges(all_time)

        # Return only dates with recorded actions; an empty history is not a zero-valued trend.
        start_14 = today - timedelta(days=13)
        recent_rows = (
            DailyActivity.query.filter(
                DailyActivity.user_id == user_id,
                DailyActivity.completed.is_(True),
                DailyActivity.activity_date >= start_14,
            )
            .order_by(DailyActivity.activity_date.asc())
            .all()
        )
        by_day = {}
        for r in recent_rows:
            k = r.activity_date.isoformat()
            if k not in by_day:
                by_day[k] = {
                    "date": k,
                    "label": r.activity_date.strftime("%b %d"),
                    "co2_saved_kg": 0.0,
                    "actions": 0,
                }
            by_day[k]["co2_saved_kg"] = round(
                by_day[k]["co2_saved_kg"] + float(r.estimated_co2_saved_kg or 0), 3
            )
            by_day[k]["actions"] += 1

        activities = (
            DailyActivity.query.filter_by(user_id=user_id)
            .order_by(DailyActivity.activity_date.desc(), DailyActivity.created_at.desc())
            .limit(30)
            .all()
        )

        challenges = [
            {
                "id": "weekly_transit_challenge",
                "title": "Family Transit Week",
                "target": 5,
                "current": weekly["public_transport_trips"] + weekly["carpool_trips"],
                "unit": "shared/transit trips",
                "description": "Take 5 public transport or carpool trips this week instead of solo driving.",
            },
            {
                "id": "weekly_energy_challenge",
                "title": "Clean Home Energy Saver",
                "target": 4,
                "current": weekly["energy_saving_actions"],
                "unit": "energy actions",
                "description": "Complete 4 household electricity-saving actions this week.",
            },
            {
                "id": "monthly_co2_challenge",
                "title": "Monthly 15 kg CO2e Goal",
                "target": 15.0,
                "current": monthly["total_co2_saved_kg"],
                "unit": "kg CO2e",
                "description": "Reach 15 kg estimated CO2e avoided across your family this month.",
            },
        ]

        return {
            "weekly": weekly,
            "monthly": monthly,
            "all_time": all_time,
            "badges": badges,
            "daily_trend": [by_day[key] for key in sorted(by_day)],
            "challenges": challenges,
            "recent_activities": [a.to_dict() for a in activities],
        }

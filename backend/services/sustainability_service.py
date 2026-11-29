import json
import logging
import math
from typing import Tuple
from flask import current_app
from google import genai
from google.genai import types
from utils import (
    TRANSPORT_FACTORS_KG_PER_KM,
    ENERGY_ACTION_SAVINGS_KG,
    calculate_transport_co2_savings,
    calculate_energy_co2_savings,
    get_emissions_methodology,
)

logger = logging.getLogger(__name__)


class SustainabilityService:
    @staticmethod
    def _general_tips(status_message: str) -> dict:
        return {
            "ai_available": False,
            "source": "general_guidance",
            "status_message": status_message,
            "tips": [
                {
                    "title": "Choose shared transport",
                    "action": "Use public transit or share a ride when it works for your route.",
                    "co2_context": "Compare estimated personal trip emissions using your distance and transport mode.",
                    "safety_consideration": "Check current air quality before choosing strenuous outdoor travel.",
                },
                {
                    "title": "Reduce home electricity use",
                    "action": "Switch off unused lighting and choose efficient appliances when replacing equipment.",
                    "co2_context": "Savings depend on the electricity mix and the energy actually avoided.",
                    "safety_consideration": "Keep ventilation and indoor comfort appropriate for your household.",
                },
                {
                    "title": "Plan walking and cycling thoughtfully",
                    "action": "For short trips, consider walking or cycling when pollution, weather, and route safety allow.",
                    "co2_context": "Avoided emissions vary with the motorized trip replaced.",
                    "safety_consideration": "Use lower-traffic routes and avoid strenuous outdoor activity during elevated pollution.",
                },
                {
                    "title": "Make lower-impact habits repeatable",
                    "action": "Group errands and plan trips to avoid unnecessary journeys.",
                    "co2_context": "Fewer or shorter motorized trips can reduce an individual's estimated travel footprint.",
                    "safety_consideration": "No individual action alone guarantees a measurable city-wide AQI change.",
                },
            ],
        }

    @staticmethod
    def compare_alternatives(payload: dict, env_data: dict) -> Tuple[dict, int]:
        try:
            distance_km = float(payload.get("distance_km"))
        except (TypeError, ValueError):
            return {"error": "distance_km must be provided as a valid number."}, 400

        if not math.isfinite(distance_km) or distance_km < 0 or distance_km > 2000:
            return {"error": "distance_km must be between 0 and 2000 km."}, 400

        baseline_mode = payload.get("baseline_mode", "petrol_car_solo")
        if baseline_mode not in TRANSPORT_FACTORS_KG_PER_KM:
            return {"error": "Invalid baseline_mode selected."}, 400

        current_aq = (env_data.get("air_quality") or {}).get("current") or {}
        us_aqi = current_aq.get("us_aqi")
        active_travel_safe = us_aqi is None or us_aqi <= 100

        candidate_modes = ["public_bus", "metro_rail", "carpool_2", "carpool_3", "electric_vehicle", "bicycle", "walking"]
        comparisons = []
        for mode in candidate_modes:
            if mode == baseline_mode:
                continue
            calc = calculate_transport_co2_savings(distance_km, baseline_mode=baseline_mode, chosen_mode=mode)
            safety_note = None
            if mode in {"bicycle", "walking"}:
                if us_aqi is not None and us_aqi > 150:
                    safety_note = (
                        f"Caution: Current US AQI is {us_aqi} (Unhealthy). Enclosed public transit or carpooling is safer "
                        "than prolonged outdoor cycling/walking."
                    )
                elif us_aqi is not None and us_aqi > 100:
                    safety_note = (
                        f"Moderate caution: Current US AQI is {us_aqi}. Sensitive individuals should keep outdoor exertion light."
                    )
                elif distance_km > 8 and mode == "walking":
                    safety_note = "Long walking distance; consider combining walking with metro or bus."
            calc["safety_note"] = safety_note
            calc["recommended_today"] = (mode not in {"bicycle", "walking"}) or active_travel_safe
            comparisons.append(calc)

        energy_options = [calculate_energy_co2_savings(k) for k in ENERGY_ACTION_SAVINGS_KG.keys()]

        return {
            "distance_km": round(distance_km, 2),
            "baseline_mode": baseline_mode,
            "current_us_aqi": us_aqi,
            "active_travel_advisory": (
                "Outdoor walking/cycling conditions are relatively favorable based on current US AQI."
                if active_travel_safe else
                "Elevated air pollution detected; prefer enclosed public transit or carpooling over strenuous outdoor active travel."
            ),
            "transport_comparisons": comparisons,
            "energy_alternatives": energy_options,
            "methodology": get_emissions_methodology(),
            "aqi_impact_disclaimer": (
                "Individual trip changes reduce your personal CO2 emissions as estimated above. "
                "Measurable city-wide AQI improvement requires collective regional emissions reductions and favorable meteorology."
            ),
        }, 200

    @staticmethod
    def get_ai_sustainability_tips(user_context: dict, env_data: dict) -> dict:
        api_key = current_app.config.get("GEMINI_API_KEY", "").strip() or current_app.config.get("GOOGLE_API_KEY", "").strip()
        model_name = current_app.config.get("GEMINI_MODEL", "gemini-3.1-flash-lite").strip() or "gemini-3.1-flash-lite"
        if not api_key or api_key == "your_google_gemini_api_key":
            return SustainabilityService._general_tips(
                "GEMINI_API_KEY is not configured. Showing practical general suggestions instead."
            )

        timeout_ms = max(1, int(current_app.config.get("HTTP_TIMEOUT_SECONDS", 12))) * 1000
        current_aq = (env_data.get("air_quality") or {}).get("current") or {}
        prompt = (
            "Provide 4 concise, practical sustainable living tips for a family based on their transport preference and today's AQI. "
            "Do NOT claim a single person's action reduces city-wide AQI. Return JSON array of {title, action, co2_context, safety_consideration}.\n"
            f"USER: {json.dumps(user_context, default=str)}\nAQI: {json.dumps(current_aq, default=str)}"
        )
        try:
            client = genai.Client(
                api_key=api_key,
                http_options=types.HttpOptions(timeout=timeout_ms),
            )
            resp = client.models.generate_content(
                model=model_name,
                contents=prompt,
                config=types.GenerateContentConfig(response_mime_type="application/json", temperature=0.3),
            )
            tips = json.loads(resp.text)
            if not isinstance(tips, list):
                raise ValueError("Gemini response must be a JSON array.")
            return {
                "ai_available": True,
                "source": model_name,
                "status_message": "Tips generated by Gemini from the available user and environmental context.",
                "tips": tips,
            }
        except Exception as exc:
            logger.warning("Sustainability AI tips unavailable; error_type=%s.", type(exc).__name__)
            return SustainabilityService._general_tips(
                "Gemini is temporarily unavailable. Showing practical general suggestions instead."
            )

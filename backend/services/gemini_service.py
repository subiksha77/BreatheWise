import json
import logging
import uuid
from datetime import datetime
from typing import Tuple, Optional
from flask import current_app
import requests
from google import genai
from google.genai import types
from extensions import db
from models import RecommendationHistory, ChatHistory, FamilyMember, UserPreference, User
from utils import classify_us_aqi, sanitize_text

logger = logging.getLogger(__name__)


class GeminiService:
    GEMINI_API_BASE = "https://generativelanguage.googleapis.com/v1beta/models"

    @staticmethod
    def _get_client():
        api_key, model_name = GeminiService._get_api_config()
        if api_key is None:
            return None, model_name
        timeout_ms = min(15, max(1, int(current_app.config.get("HTTP_TIMEOUT_SECONDS", 12)))) * 1000
        client = genai.Client(
            api_key=api_key,
            http_options=types.HttpOptions(timeout=timeout_ms),
        )
        return client, model_name
    
    @staticmethod
    def _get_api_config() -> Tuple[Optional[str], str]:
        """Get API key and model configuration."""
        api_key = current_app.config.get("GEMINI_API_KEY", "").strip()
        if not api_key:
            api_key = current_app.config.get("GOOGLE_API_KEY", "").strip()
        
        model_name = current_app.config.get("GEMINI_MODEL", "gemini-3.1-flash-lite").strip() or "gemini-3.1-flash-lite"
        
        if not api_key or api_key == "your_google_gemini_api_key":
            return None, model_name
        
        return api_key, model_name
    
    @staticmethod
    def _call_gemini_api(
        api_key: str,
        model_name: str,
        prompt: str,
        json_response: bool = False,
        temperature: float = 0.3,
        max_tokens: int = 2048,
        timeout: int = 25
    ) -> Tuple[Optional[dict], Optional[str]]:
        """
        Call Gemini API using native REST API with correct authentication.
        
        Returns:
            (response_dict, error_message)
        """
        url = f"{GeminiService.GEMINI_API_BASE}/{model_name}:generateContent"
        
        headers = {
            "Content-Type": "application/json",
            "x-goog-api-key": api_key,
        }
        params = None
        
        payload = {
            "contents": [{
                "parts": [{
                    "text": prompt
                }]
            }],
            "generationConfig": {
                "temperature": temperature,
                "maxOutputTokens": max_tokens,
            }
        }
        
        if json_response:
            payload["generationConfig"]["response_mime_type"] = "application/json"
        
        connect_timeout = min(10, int(timeout))
        read_timeout = min(15, int(timeout))

        for attempt in range(1):
            try:
                response = requests.post(
                    url,
                    headers=headers,
                    params=params,
                    json=payload,
                    timeout=(connect_timeout, read_timeout),
                )

                if response.status_code == 200:
                    data = response.json()
                    candidates = data.get("candidates", [])
                    if candidates:
                        text = candidates[0].get("content", {}).get("parts", [{}])[0].get("text", "")
                        return {"text": text, "raw": data}, None
                    return None, "Gemini returned no candidates"

                if response.status_code == 400:
                    error_msg = response.json().get("error", {}).get("message", "Bad request")
                    logger.error("Gemini API returned HTTP 400 for a malformed request")
                    return None, f"Invalid request: {error_msg}"
                if response.status_code in (401, 403):
                    logger.error("Gemini authentication/authorization failed with HTTP %s", response.status_code)
                    return None, "Authentication or authorization failed - check GEMINI_API_KEY"
                if response.status_code == 404:
                    logger.error("Gemini model not found")
                    return None, f"Model {model_name} not found"
                if response.status_code == 429:
                    logger.warning("Gemini API rate limit exceeded")
                    return None, "Rate limit exceeded - try again later"
                if response.status_code == 503:
                    logger.warning("Gemini API service unavailable")
                    return None, "Gemini service unavailable"
                if 500 <= response.status_code < 600:
                    return None, f"API error: {response.status_code}"

                return None, f"API error: {response.status_code}"
            except requests.Timeout:
                logger.warning("Gemini API timed out")
                return None, "Request timed out"
            except requests.RequestException as exc:
                logger.error("Gemini API transport failure")
                return None, f"Transport error: {exc.__class__.__name__}"

        return None, "Gemini request failed"

    @staticmethod
    def list_available_models(api_key: str, timeout: int = 12) -> Tuple[list, Optional[str]]:
        url = "https://generativelanguage.googleapis.com/v1beta/models"
        try:
            response = requests.get(
                url,
                headers={"x-goog-api-key": api_key},
                params={"pageSize": 100},
                timeout=(min(10, timeout), min(15, timeout)),
            )
            if response.status_code != 200:
                return [], f"HTTP {response.status_code}"
            names = [
                model.get("name", "").replace("models/", "")
                for model in response.json().get("models", [])
                if model.get("name")
            ]
            return names, None
        except requests.RequestException:
            return [], "Model discovery request failed"

    @staticmethod
    def _build_user_context(user_id: int) -> dict:
        user = db.session.get(User, user_id)
        pref = UserPreference.query.filter_by(user_id=user_id).first()
        family = FamilyMember.query.filter_by(user_id=user_id).all()
        return {
            "user": {
                "city": user.city if user else "Unknown",
                "preferred_transport": user.preferred_transport if user else "public_transit",
                "occupation": user.occupation if user else "",
                "lifestyle_preferences": (user.lifestyle_preferences or {}) if user else {},
            },
            "schedules_and_home": {
                "work_schedule": pref.work_schedule if pref else "09:00 - 18:00",
                "school_schedule": pref.school_schedule if pref else "08:30 - 15:30",
                "indoor_purifier_available": bool(pref.indoor_purifier_available) if pref else False,
                "home_ventilation_type": pref.home_ventilation_type if pref else "natural_windows",
                "aqi_standard_preference": pref.aqi_standard if pref else "us_aqi",
            },
            "family_profiles": [
                {
                    "name": m.name,
                    "age_group": m.age_group,
                    "activity_level": m.activity_level,
                    "sensitivity_category": m.sensitivity_category,
                }
                for m in family
            ],
        }

    @staticmethod
    def generate_daily_routine(user_id: int, location_name: str, lat: float, lon: float, env_data: dict) -> Tuple[dict, int]:
        user_ctx = GeminiService._build_user_context(user_id)
        aq = env_data.get("air_quality") or {}
        wx = env_data.get("weather") or {}
        current_aq = aq.get("current") or {}
        current_wx = wx.get("current") or {}

        snapshot = {
            "location_name": location_name,
            "air_quality_source": aq.get("source_attribution"),
            "cpcb_aqi": aq.get("cpcb_aqi"),
            "air_quality_data_type": aq.get("data_type"),
            "air_quality_timestamp": aq.get("last_updated"),
            "air_quality_timezone": aq.get("timezone"),
            "air_quality_freshness": aq.get("freshness"),
            "weather_source": wx.get("source_attribution"),
            "weather_data_type": wx.get("data_type"),
            "weather_timestamp": wx.get("last_updated"),
            "weather_timezone": wx.get("timezone"),
            "weather_freshness": wx.get("freshness"),
            "us_aqi": current_aq.get("us_aqi"),
            "european_aqi": current_aq.get("european_aqi"),
            "pm2_5": current_aq.get("pm2_5"),
            "pm10": current_aq.get("pm10"),
            "ozone": current_aq.get("ozone"),
            "nitrogen_dioxide": current_aq.get("nitrogen_dioxide"),
            "temperature_c": current_wx.get("temperature_c"),
            "humidity_percent": current_wx.get("humidity_percent"),
            "wind_speed_kmh": current_wx.get("wind_speed_kmh"),
            "weather_description": current_wx.get("weather_description"),
            "forecast_24h_sample": aq.get("forecast_24h") or [],
        }

        api_key, model_name = GeminiService._get_api_config()
        if api_key is None:
            fallback = GeminiService._deterministic_daily_routine(location_name, snapshot, user_ctx)
            GeminiService._save_recommendation(
                user_id, "daily_planner", location_name, lat, lon, snapshot, fallback, "deterministic_baseline"
            )
            return {
                "ai_available": False,
                "source": "deterministic_baseline",
                "status_message": "GEMINI_API_KEY is not configured in backend/.env. Showing a rule-based plan from available provider data.",
                "plan": fallback,
                "environmental_snapshot": snapshot,
            }, 200

        prompt = (
            "You are an environmental health & urban air quality assistant. "
            "Generate a personalized daily routine for Morning, Afternoon, Evening, and Night based STRICTLY on the "
            "available environmental provider data (including model estimates and forecasts, and station observations only when supplied), "
            "weather, user lifestyle, work/school schedules, and family profiles. "
            "Rules:\n"
            "- Never invent environmental readings. If any metric is null, acknowledge it is unavailable.\n"
            "- Treat Open-Meteo air and weather values as model output/forecasts, not monitoring-station observations; US AQI is on the US EPA scale.\n"
            "- Recommend an outdoor time only when a forecast value is present for that same day period; quote the supplied time/value exactly and call it a forecast.\n"
            "- Do not infer rush-hour peaks, morning inversions, evening pollution, or a cleaner time from current readings alone.\n"
            "- Never provide medical diagnosis; recommend following official public health advisories when US AQI > 150.\n"
            "- Every time period (morning, afternoon, evening, night) MUST contain a list of 1-2 items, each with keys: "
            "suggested_action, reason, expected_benefit, priority (High|Medium|Low), alternative_action.\n"
            "- Return valid JSON with top-level keys: summary, morning, afternoon, evening, night, family_notes.\n\n"
            f"ENVIRONMENTAL_DATA:\n{json.dumps(snapshot, default=str)}\n\n"
            f"USER_AND_FAMILY_CONTEXT:\n{json.dumps(user_ctx, default=str)}"
        )

        response_data, error = GeminiService._call_gemini_api(
            api_key=api_key,
            model_name=model_name,
            prompt=prompt,
            json_response=True,
            temperature=0.3,
            max_tokens=2048,
            timeout=25
        )
        
        if response_data and not error:
            try:
                parsed = json.loads(response_data['text'])
                GeminiService._save_recommendation(
                    user_id, "daily_planner", location_name, lat, lon, snapshot, parsed, model_name
                )
                return {
                    "ai_available": True,
                    "source": model_name,
                    "status_message": "Personalized routine generated by Google Gemini using the environmental data and forecast shown below.",
                    "plan": parsed,
                    "environmental_snapshot": snapshot,
                }, 200
            except json.JSONDecodeError as e:
                logger.error(f"Gemini JSON parse error: {e}")
                error = "Invalid JSON response from Gemini"
        
        # Fallback on error
        logger.warning(f"Gemini daily routine failed: {error}")
        fallback = GeminiService._deterministic_daily_routine(location_name, snapshot, user_ctx)
        return {
            "ai_available": False,
            "source": "deterministic_baseline",
            "status_message": f"Gemini API unavailable ({error}). Showing a rule-based plan from available provider data.",
            "plan": fallback,
            "environmental_snapshot": snapshot,
        }, 200

    @staticmethod
    def generate_indoor_advice(
        user_id: int,
        location_name: str,
        lat: float,
        lon: float,
        env_data: dict,
        home_context: dict,
    ) -> Tuple[dict, int]:
        user_ctx = GeminiService._build_user_context(user_id)
        current_aq = (env_data.get("air_quality") or {}).get("current") or {}
        current_wx = (env_data.get("weather") or {}).get("current") or {}
        snapshot = {
            "location_name": location_name,
            "air_quality_source": (env_data.get("air_quality") or {}).get("source_attribution"),
            "cpcb_aqi": (env_data.get("air_quality") or {}).get("cpcb_aqi"),
            "air_quality_data_type": (env_data.get("air_quality") or {}).get("data_type"),
            "air_quality_timestamp": (env_data.get("air_quality") or {}).get("last_updated"),
            "air_quality_timezone": (env_data.get("air_quality") or {}).get("timezone"),
            "air_quality_freshness": (env_data.get("air_quality") or {}).get("freshness"),
            "weather_source": (env_data.get("weather") or {}).get("source_attribution"),
            "weather_data_type": (env_data.get("weather") or {}).get("data_type"),
            "weather_timestamp": (env_data.get("weather") or {}).get("last_updated"),
            "weather_timezone": (env_data.get("weather") or {}).get("timezone"),
            "weather_freshness": (env_data.get("weather") or {}).get("freshness"),
            "us_aqi": current_aq.get("us_aqi"),
            "pm2_5": current_aq.get("pm2_5"),
            "pm10": current_aq.get("pm10"),
            "ozone": current_aq.get("ozone"),
            "temperature_c": current_wx.get("temperature_c"),
            "humidity_percent": current_wx.get("humidity_percent"),
            "home_context": home_context,
        }

        api_key, model_name = GeminiService._get_api_config()
        if api_key is None:
            fallback = GeminiService._deterministic_indoor_advice(snapshot, user_ctx)
            GeminiService._save_recommendation(
                user_id, "indoor_advisor", location_name, lat, lon, snapshot, fallback, "deterministic_baseline"
            )
            return {
                "ai_available": False,
                "source": "deterministic_baseline",
                "status_message": "GEMINI_API_KEY is not configured. Showing evidence-based indoor guidance based on available provider data.",
                "advice": fallback,
                "environmental_snapshot": snapshot,
            }, 200

        prompt = (
            "You are an Indoor Air Quality Advisor. Provide practical, science-backed indoor air guidance tailored to the "
            "provided outdoor AQI, weather, and home profile.\n"
            "STRICT SCIENTIFIC RULES:\n"
            "1. Cover: HEPA air purifier recommendations, filter maintenance, proper ventilation timing, indoor dust reduction, "
            "damp cleaning methods, avoiding indoor smoke and incense, and managing outdoor air entry during severe pollution.\n"
            "2. Treat outdoor Open-Meteo values as model output, not station observations. A single current value cannot identify a clean ventilation time; state when timing data is unavailable.\n"
            "3. Explain WHY each suggestion is useful.\n"
            "4. NEVER claim houseplants replace mechanical air filtration (clarify they do not significantly remove indoor PM2.5/gases).\n"
            "5. NEVER claim ozone generators are safe (explicitly advise avoiding ozone-generating purifiers).\n"
            "6. Return valid JSON with keys: overview, ventilation_window, recommendations (array of {topic, action, why_useful, priority}), safety_notes (array of strings).\n\n"
            f"DATA:\n{json.dumps(snapshot, default=str)}\nUSER_CONTEXT:\n{json.dumps(user_ctx, default=str)}"
        )

        response_data, error = GeminiService._call_gemini_api(
            api_key, model_name, prompt, json_response=True, temperature=0.3,
            max_tokens=2048, timeout=25,
        )
        if response_data and not error:
            try:
                parsed = json.loads(response_data["text"])
            except json.JSONDecodeError:
                parsed = None
                error = "Invalid JSON response from Gemini"
        else:
            parsed = None

        if parsed is not None:
            GeminiService._save_recommendation(
                user_id, "indoor_advisor", location_name, lat, lon, snapshot, parsed, model_name
            )
            return {
                "ai_available": True,
                "source": model_name,
                "status_message": "Indoor air quality plan generated by Google Gemini.",
                "advice": parsed,
                "environmental_snapshot": snapshot,
            }, 200
        fallback = GeminiService._deterministic_indoor_advice(snapshot, user_ctx)
        return {
            "ai_available": False,
            "source": "deterministic_baseline",
            "status_message": f"Gemini API unavailable ({error}). Showing evidence-based baseline guidance.",
            "advice": fallback,
            "environmental_snapshot": snapshot,
        }, 200

    @staticmethod
    def chat_with_assistant(
        user_id: int,
        message: str,
        session_id: Optional[str],
        location_name: str,
        env_data: dict,
    ) -> Tuple[dict, int]:
        cleaned_msg = sanitize_text(message, max_length=1500)
        if not cleaned_msg:
            return {"error": "Message cannot be empty."}, 400

        sid = sanitize_text(session_id, max_length=64) or str(uuid.uuid4())
        user_ctx = GeminiService._build_user_context(user_id)
        aq = env_data.get("air_quality") or {}
        wx = env_data.get("weather") or {}
        stations = env_data.get("monitoring_stations") or {}

        context_snapshot = {
            "location_name": location_name,
            "air_quality_available": aq.get("available", False),
            "cpcb_aqi": aq.get("cpcb_aqi"),
            "air_quality_source": aq.get("source_attribution"),
            "air_quality_data_type": aq.get("data_type"),
            "air_quality_freshness": aq.get("freshness"),
            "air_quality_timezone": aq.get("timezone"),
            "air_quality_current": aq.get("current"),
            "air_quality_units": aq.get("units"),
            "weather_available": wx.get("available", False),
            "weather_source": wx.get("source_attribution"),
            "weather_data_type": wx.get("data_type"),
            "weather_freshness": wx.get("freshness"),
            "weather_timezone": wx.get("timezone"),
            "weather_current": wx.get("current"),
            "ground_stations_available": stations.get("available", False),
            "ground_stations": [
                {
                    "name": station.get("name"),
                    "distance_m": station.get("distance_m"),
                    "observation_status": station.get("observation_status"),
                    "latest_measurements": station.get("latest_measurements") or [],
                }
                for station in (stations.get("stations") or [])[:3]
            ],
            "air_quality_timestamp": aq.get("last_updated"),
            "weather_timestamp": wx.get("last_updated"),
        }

        recent_history = (
            ChatHistory.query.filter_by(user_id=user_id, session_id=sid)
            .order_by(ChatHistory.created_at.desc())
            .limit(8)
            .all()
        )
        recent_history.reverse()

        user_entry = ChatHistory(
            user_id=user_id,
            session_id=sid,
            role="user",
            message=cleaned_msg,
            context_snapshot=context_snapshot,
        )
        db.session.add(user_entry)
        db.session.commit()

        api_key, model_name = GeminiService._get_api_config()
        if api_key is None:
            reply_text = GeminiService._missing_key_chat_response(cleaned_msg, location_name, context_snapshot)
            assistant_entry = ChatHistory(
                user_id=user_id,
                session_id=sid,
                role="assistant",
                message=reply_text,
                context_snapshot=context_snapshot,
            )
            db.session.add(assistant_entry)
            db.session.commit()
            return {
                "session_id": sid,
                "ai_available": False,
                "source": "system_notice",
                "reply": reply_text,
                "context_snapshot": context_snapshot,
            }, 200

        history_text = "\n".join([f"{h.role.upper()}: {h.message}" for h in recent_history])
        system_instruction = (
            "You are the Urban Air Quality Assistant ('Breathe Smarter. Live Healthier. Build a Cleaner Tomorrow.'). "
            "Answer clearly, empathetically, and concisely for families.\n"
            "STRICT RULES:\n"
            "1. Only quote environmental readings present in ENVIRONMENTAL_CONTEXT. Never invent numbers.\n"
            "2. If data is missing or unavailable, explicitly state that it is unavailable.\n"
            "3. Treat Open-Meteo data as model estimates/forecasts, not monitoring-station observations; disclose its timestamp and freshness when relevant.\n"
            "4. Distinguish US AQI (EPA scale) from India CPCB AQI; never mislabel US AQI as CPCB AQI.\n"
            "5. Never diagnose medical conditions. If pollution is Unhealthy/Severe (US AQI > 150) or user mentions symptoms, "
            "advise following official public health guidance (WHO, local health authority, CPCB/EPA) and consulting healthcare professionals.\n"
            "6. Never claim houseplants replace HEPA filtration or that ozone generators are safe.\n"
            "7. Never claim an individual action alone directly lowers city-wide AQI."
        )

        full_prompt = (
            f"{system_instruction}\n\n"
            f"ENVIRONMENTAL_CONTEXT:\n{json.dumps(context_snapshot, default=str)}\n\n"
            f"USER_AND_FAMILY_CONTEXT:\n{json.dumps(user_ctx, default=str)}\n\n"
            f"RECENT_CONVERSATION:\n{history_text}\n\n"
            f"USER_QUESTION: {cleaned_msg}"
        )

        response_data, error = GeminiService._call_gemini_api(
            api_key, model_name, full_prompt, json_response=False, temperature=0.4,
            max_tokens=1024, timeout=25,
        )
        if response_data and not error:
            reply_text = response_data["text"] or "I could not generate a response right now. Please try again."
            assistant_entry = ChatHistory(
                user_id=user_id,
                session_id=sid,
                role="assistant",
                message=reply_text,
                context_snapshot=context_snapshot,
            )
            db.session.add(assistant_entry)
            db.session.commit()
            return {
                "session_id": sid,
                "ai_available": True,
                "source": model_name,
                "reply": reply_text,
                "context_snapshot": context_snapshot,
            }, 200
        err_reply = (
            "I couldn't reach the Gemini AI service right now "
            f"({error}). For {location_name}, the latest fetched US AQI is "
            f"{(context_snapshot.get('air_quality_current') or {}).get('us_aqi', 'unavailable')} "
            f"and PM2.5 is {(context_snapshot.get('air_quality_current') or {}).get('pm2_5', 'unavailable')} μg/m³."
        )
        assistant_entry = ChatHistory(
            user_id=user_id,
            session_id=sid,
            role="assistant",
            message=err_reply,
            context_snapshot=context_snapshot,
        )
        db.session.add(assistant_entry)
        db.session.commit()
        return {
            "session_id": sid,
            "ai_available": False,
            "source": "error_fallback",
            "reply": err_reply,
            "context_snapshot": context_snapshot,
        }, 200

    @staticmethod
    def _save_recommendation(
        user_id: int,
        module_type: str,
        location_name: str,
        lat: float,
        lon: float,
        snapshot: dict,
        payload: dict,
        source_model: str,
    ) -> None:
        try:
            rec = RecommendationHistory(
                user_id=user_id,
                module_type=module_type,
                location_name=location_name,
                latitude=lat,
                longitude=lon,
                environmental_snapshot=snapshot,
                recommendations_payload=payload,
                source_model=source_model,
            )
            db.session.add(rec)
            db.session.commit()
        except Exception as exc:
            logger.warning("Could not persist recommendation history: %s", exc)
            db.session.rollback()

    @staticmethod
    def _deterministic_daily_routine(location_name: str, snapshot: dict, user_ctx: dict) -> dict:
        us_aqi = snapshot.get("us_aqi")
        pm25 = snapshot.get("pm2_5")
        temp = snapshot.get("temperature_c")
        high_pollution = us_aqi is not None and us_aqi > 100
        severe = us_aqi is not None and us_aqi > 150

        aqi_str = f"US AQI {us_aqi}" if us_aqi is not None else "unavailable AQI"
        pm_str = f"PM2.5 {pm25} μg/m³" if pm25 is not None else "unavailable PM2.5"
        temp_str = f"Current modeled temperature {temp}°C" if temp is not None else "current temperature unavailable"
        forecast_periods = {
            "morning": lambda hour: 6 <= hour < 11,
            "afternoon": lambda hour: 11 <= hour < 16,
            "evening": lambda hour: 16 <= hour < 20,
            "night": lambda hour: hour >= 20 or hour < 6,
        }
        period_windows = {}
        for period, includes_hour in forecast_periods.items():
            candidates = []
            for item in snapshot.get("forecast_24h_sample") or []:
                if not isinstance(item, dict) or not isinstance(item.get("us_aqi"), (int, float)):
                    continue
                timestamp = item.get("time") or item.get("hour_label") or ""
                try:
                    hour = datetime.fromisoformat(str(timestamp).replace("Z", "+00:00")).hour
                except ValueError:
                    continue
                if includes_hour(hour):
                    candidates.append(item)
            best = min(candidates, key=lambda item: item["us_aqi"]) if candidates else None
            if best and best["us_aqi"] <= 100:
                timestamp = best.get("hour_label") or best.get("time")
                period_windows[period] = (
                    f"The available model forecast for {period} is lowest at {timestamp} "
                    f"(US AQI {best['us_aqi']}); check local guidance because street-level conditions may differ."
                )
            elif best:
                period_windows[period] = (
                    f"The lowest US AQI in the available {period} forecast is {best['us_aqi']}; "
                    "no lower-pollution outdoor window is identified in this period."
                )
            else:
                period_windows[period] = f"No usable hourly AQI forecast is available for {period}."

        def outdoor_action(period: str) -> str:
            window = period_windows[period]
            has_lower_forecast = "is lowest at" in window
            if has_lower_forecast:
                return f"If outdoor activity is needed, consider the forecast time for {period}. {window}"
            return f"Check an official local air-quality advisory before outdoor exertion; choose an indoor alternative if conditions are unsuitable. {window}"

        def activity_note(period: str) -> str:
            return (
                f"Current conditions available for {location_name}: {aqi_str}, {pm_str}, {temp_str}. "
                f"{period_windows[period]}"
            )

        return {
            "summary": (
                f"Evidence-based routine for {location_name}: {aqi_str}, {pm_str}, {temp_str}. "
                "Open-Meteo values are model estimates, not ground-station observations."
            ),
            "morning": [
                {
                    "suggested_action": outdoor_action("morning"),
                    "reason": activity_note("morning"),
                    "expected_benefit": "Supports an informed decision about outdoor exposure without assuming future conditions.",
                    "priority": "High" if high_pollution else "Medium",
                    "alternative_action": "Choose indoor movement if outdoor conditions are unsuitable or forecast data is unavailable.",
                }
            ],
            "afternoon": [
                {
                    "suggested_action": (
                        "Limit prolonged or heavy outdoor exertion and follow local public-health advice."
                        if high_pollution else
                        outdoor_action("afternoon")
                    ),
                    "reason": activity_note("afternoon"),
                    "expected_benefit": "Keeps activity decisions aligned with the available measured/modelled information.",
                    "priority": "High" if high_pollution else "Medium",
                    "alternative_action": "Use a clean indoor space for activity if current local conditions are unsuitable.",
                }
            ],
            "evening": [
                {
                    "suggested_action": (
                        "Avoid strenuous outdoor activity and follow official local health advisories."
                        if severe else
                        outdoor_action("evening")
                    ),
                    "reason": activity_note("evening"),
                    "expected_benefit": "Avoids assuming an evening pollution peak without supporting location-specific data.",
                    "priority": "High" if high_pollution else "Medium",
                    "alternative_action": "Choose indoor activity and use filtration if available when outdoor conditions are unsuitable.",
                }
            ],
            "night": [
                {
                    "suggested_action": "Avoid indoor smoke sources such as smoking, incense, and mosquito coils; use a kitchen exhaust vent while cooking.",
                    "reason": f"Outdoor readings ({aqi_str}, {pm_str}) do not measure indoor air. Source control can reduce avoidable indoor pollution.",
                    "expected_benefit": "Reduces indoor pollution from combustion sources.",
                    "priority": "High" if high_pollution else "Low",
                    "alternative_action": "Use damp dusting and follow the air-cleaner manufacturer's filter maintenance guidance.",
                }
            ],
            "family_notes": [
                "This is general environmental guidance, not medical advice. Outdoor model estimates may differ from nearby conditions; follow local public-health advisories."
            ],
        }

    @staticmethod
    def _deterministic_indoor_advice(snapshot: dict, user_ctx: dict) -> dict:
        us_aqi = snapshot.get("us_aqi")
        high = us_aqi is not None and us_aqi > 100
        has_purifier = user_ctx["schedules_and_home"].get("indoor_purifier_available", False)

        return {
            "overview": (
                f"Indoor air strategy for {snapshot.get('location_name')} "
                f"(Outdoor US AQI: {us_aqi if us_aqi is not None else 'Unavailable'}). "
                + ("Limit outdoor-air infiltration while elevated modeled levels persist, then recheck local data."
                   if high else
                   "Choose ventilation timing using current local air-quality information; this reading does not identify a daily low-pollution window.")
            ),
            "ventilation_window": (
                "When the current modeled US AQI is elevated, consider limiting outdoor-air infiltration while those conditions persist and recheck local data before ventilating."
                if high else
                "Use current local air-quality information to choose a ventilation time. A single current reading cannot identify the cleanest time of day."
            ),
            "recommendations": [
                {
                    "topic": "HEPA Air Purification",
                    "action": (
                        "Run your mechanical HEPA air cleaner in occupied rooms according to the manufacturer's instructions and room-size/CADR guidance."
                        if has_purifier else
                        "Consider a properly sized mechanical HEPA air purifier; avoid devices that intentionally generate ozone."
                    ),
                    "why_useful": "Mechanical filtration can reduce airborne particles when the unit is appropriately sized, maintained, and operated.",
                    "priority": "High" if high else "Medium",
                },
                {
                    "topic": "Filter Maintenance",
                    "action": "Inspect and clean or replace filters according to the manufacturer's schedule and the device's usage conditions.",
                    "why_useful": "Maintaining filters helps the device continue to operate as designed.",
                    "priority": "Medium",
                },
                {
                    "topic": "Damp Cleaning & Dust Reduction",
                    "action": "Use damp microfiber cloths and wet mopping instead of dry sweeping or feather dusting.",
                    "why_useful": "Dry sweeping kicks settled PM10 and allergens back into breathing zones.",
                    "priority": "High",
                },
                {
                    "topic": "Avoid Indoor Smoke & Incense",
                    "action": "Eliminate indoor tobacco smoke, incense sticks, scented candles, and mosquito coils; always run kitchen range hoods.",
                    "why_useful": "Indoor combustion is a major controllable source of PM2.5, CO, and NO2 indoors.",
                    "priority": "High",
                },
                {
                    "topic": "Managing Outdoor Air Entry",
                    "action": "Use door sweeps/weatherstripping on exterior doors and close trickle vents facing busy roads during smog spikes.",
                    "why_useful": "Reduces uncontrolled infiltration of polluted ambient air during winter inversions.",
                    "priority": "High" if high else "Low",
                },
            ],
            "safety_notes": [
                "Houseplants do not replace mechanical HEPA filtration and do not meaningfully reduce indoor PM2.5.",
                "Avoid ozone generators or air cleaners that emit ozone—ozone irritates airways even at low concentrations.",
            ],
        }

    @staticmethod
    def _missing_key_chat_response(question: str, location_name: str, ctx: dict) -> str:
        aq = ctx.get("air_quality_current") or {}
        wx = ctx.get("weather_current") or {}
        us_aqi = aq.get("us_aqi")
        pm25 = aq.get("pm2_5")
        temp = wx.get("temperature_c")
        question_lower = question.lower()

        if "pm2.5" in question_lower or "pm 2.5" in question_lower:
            answer = (
                "PM2.5 means airborne particulate matter with a diameter of 2.5 micrometres or smaller. "
                "These fine particles can be inhaled deeply into the respiratory system. The PM2.5 value below "
                "is an atmospheric model estimate, not a personal exposure measurement."
            )
        elif "aqi" in question_lower or "air quality index" in question_lower:
            answer = (
                "AQI is an index that summarizes air pollution using a defined scale. The reading below is US AQI "
                "(the US EPA scale), not India's official CPCB AQI; different standards can produce different values."
            )
        elif any(term in question_lower for term in ("outside", "go out", "safe to", "exercise", "walk", "cycle")):
            classification = classify_us_aqi(us_aqi) if us_aqi is not None else None
            answer = (
                f"The available US AQI is {us_aqi} ({classification['level']}). {classification['guidance']}"
                if classification else
                "Current air-quality data is unavailable, so I cannot assess outdoor conditions for this location."
            )
        elif any(term in question_lower for term in ("family", "severe smog", "protect")):
            answer = (
                "When pollution is elevated, consider reducing prolonged or strenuous outdoor activity, keep windows "
                "closed during local pollution peaks when practical, and use a properly sized HEPA air cleaner if "
                "available. Follow current guidance from your local public-health authority, especially during severe episodes."
            )
        elif any(term in question_lower for term in ("indoor", "purifier", "ventilat", "dust")):
            answer = (
                "For indoor air, reduce smoke and other pollution sources, use a properly sized mechanical HEPA purifier "
                "if available, maintain its filter as directed, and damp-dust instead of dry sweeping. Ventilate when "
                "outdoor air is cleaner and conditions allow. Avoid ozone-generating air cleaners."
            )
        elif any(term in question_lower for term in ("carbon footprint", "carbon", "co2", "emission", "sustainable")):
            answer = (
                "To reduce an individual travel footprint, consider public transport, sharing a ride, or walking/cycling "
                "when air quality, weather, and route safety permit. Savings depend on the trip and transport modes "
                "replaced; one person's action does not guarantee a city-wide AQI change."
            )
        else:
            answer = (
                "I can explain common air-quality terms and offer general, non-medical guidance. For a personalized "
                "conversation, configure the Gemini API key."
            )

        lines = [
            "Gemini GenAI is currently not active because `GEMINI_API_KEY` is not configured in `backend/.env`.",
            answer,
            f"Available environmental context for **{location_name}** (Open-Meteo):",
            f"- **US AQI (EPA scale)**: {us_aqi if us_aqi is not None else 'Unavailable'}",
            f"- **PM2.5**: {f'{pm25} μg/m³' if pm25 is not None else 'Unavailable'}",
            f"- **Temperature**: {f'{temp} °C' if temp is not None else 'Unavailable'}",
            "",
            "To enable full conversational AI responses, add a valid `GEMINI_API_KEY` to `backend/.env` and restart the Flask server.",
        ]
        return "\n".join(lines)

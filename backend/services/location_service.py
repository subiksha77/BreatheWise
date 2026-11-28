import logging
from typing import Tuple, Optional
import requests
from flask import current_app
from extensions import db
from models import SavedLocation
from utils import sanitize_text, validate_coordinates

logger = logging.getLogger(__name__)

class LocationService:
    OPEN_METEO_GEOCODE_URL = "https://geocoding-api.open-meteo.com/v1/search"
    NOMINATIM_REVERSE_URL = "https://nominatim.openstreetmap.org/reverse"

    @staticmethod
    def search_cities(query: str, count: int = 8) -> Tuple[dict, int]:
        cleaned = sanitize_text(query, max_length=100)
        if len(cleaned) < 2:
            return {"results": [], "message": "Enter at least 2 characters to search."}, 200

        timeout = (10, 15)
        try:
            resp = requests.get(
                LocationService.OPEN_METEO_GEOCODE_URL,
                params={"name": cleaned, "count": min(max(int(count), 1), 15), "language": "en", "format": "json"},
                timeout=timeout,
            )
            if resp.status_code == 429:
                return {"error": "Geocoding rate limit exceeded. Please try again shortly.", "results": []}, 429
            resp.raise_for_status()
            data = resp.json()
            raw_results = data.get("results") or []
            formatted = []
            for item in raw_results:
                parts = [p for p in [item.get("name"), item.get("admin1"), item.get("country")] if p]
                formatted.append(
                    {
                        "id": item.get("id"),
                        "name": item.get("name"),
                        "region": item.get("admin1") or "",
                        "country": item.get("country") or "",
                        "country_code": item.get("country_code") or "",
                        "display_name": ", ".join(parts),
                        "latitude": item.get("latitude"),
                        "longitude": item.get("longitude"),
                        "timezone": item.get("timezone") or "auto",
                        "population": item.get("population"),
                    }
                )
            return {
                "results": formatted,
                "source": "Open-Meteo Geocoding API",
                "message": None if formatted else f"No supported locations found for “{cleaned}”. Try another spelling or nearby city.",
            }, 200
        except requests.Timeout:
            logger.warning("Geocoding request timed out for query=%s", cleaned)
            return {"error": "City search timed out. Please try again.", "results": []}, 504
        except requests.RequestException as exc:
            logger.error("Geocoding error: %s", exc)
            return {"error": "Unable to reach city search service right now.", "results": []}, 502

    @staticmethod
    def reverse_geocode(lat, lon) -> Tuple[dict, int]:
        ok, coords, err = validate_coordinates(lat, lon)
        if not ok:
            return {"error": err}, 400

        lat_f, lon_f = coords
        timeout = (10, 15)
        try:
            resp = requests.get(
                LocationService.NOMINATIM_REVERSE_URL,
                params={"lat": lat_f, "lon": lon_f, "format": "jsonv2", "zoom": 10},
                headers={"User-Agent": "UrbanAirQualityAssistant/1.0 (environmental-app)"},
                timeout=timeout,
            )
            resp.raise_for_status()
            data = resp.json()
            addr = data.get("address") or {}
            city = addr.get("city") or addr.get("town") or addr.get("village") or addr.get("county")
            if not city:
                return {"error": "The selected coordinates could not be matched to a named location."}, 404
            region = addr.get("state") or addr.get("region") or ""
            country = addr.get("country") or ""
            parts = [p for p in [city, region, country] if p]
            return {
                "name": city,
                "region": region,
                "country": country,
                "display_name": ", ".join(parts),
                "latitude": lat_f,
                "longitude": lon_f,
                "source": "OpenStreetMap Nominatim",
            }, 200
        except requests.RequestException as exc:
            logger.warning("Reverse geocoding failed for (%s, %s): %s", lat_f, lon_f, exc)
            return {"error": "Reverse geocoding is unavailable. Search for a city instead."}, 502

    @staticmethod
    def list_saved_locations(user_id: int) -> list:
        locs = SavedLocation.query.filter_by(user_id=user_id).order_by(
            SavedLocation.is_default.desc(), SavedLocation.created_at.desc()
        ).all()
        return [loc.to_dict() for loc in locs]

    @staticmethod
    def save_location(user_id: int, payload: dict) -> Tuple[Optional[dict], Optional[str], int]:
        label = sanitize_text(payload.get("label") or payload.get("city"), max_length=100)
        city = sanitize_text(payload.get("city"), max_length=120)
        if not city:
            return None, "City name is required.", 400

        ok, coords, err = validate_coordinates(payload.get("latitude"), payload.get("longitude"))
        if not ok:
            return None, err, 400

        is_default = bool(payload.get("is_default", False))
        if is_default:
            SavedLocation.query.filter_by(user_id=user_id, is_default=True).update({"is_default": False})

        loc = SavedLocation.query.filter_by(
            user_id=user_id,
            latitude=coords[0],
            longitude=coords[1],
        ).first()
        created = loc is None
        if loc:
            loc.label = label or city
            loc.city = city
            loc.region = sanitize_text(payload.get("region"), max_length=120)
            loc.country = sanitize_text(payload.get("country"), max_length=120)
            loc.is_default = is_default or loc.is_default
        else:
            loc = SavedLocation(
                user_id=user_id,
                label=label or city,
                city=city,
                region=sanitize_text(payload.get("region"), max_length=120),
                country=sanitize_text(payload.get("country"), max_length=120),
                latitude=coords[0],
                longitude=coords[1],
                is_default=is_default,
            )
            db.session.add(loc)
        if is_default:
            from models import User

            user = db.session.get(User, user_id)
            if user:
                user.city = city
                user.latitude, user.longitude = coords
        db.session.commit()
        return loc.to_dict(), None, 201 if created else 200

    @staticmethod
    def delete_saved_location(user_id: int, location_id: int) -> Tuple[bool, Optional[str], int]:
        loc = SavedLocation.query.filter_by(id=location_id, user_id=user_id).first()
        if not loc:
            return False, "Saved location not found.", 404
        db.session.delete(loc)
        db.session.commit()
        return True, None, 200

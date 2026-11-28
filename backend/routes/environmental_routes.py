from flask import Blueprint, request, jsonify
from services import EnvironmentalService

environmental_bp = Blueprint("environment", __name__, url_prefix="/api/environment")


def _resolve_coords():
    return request.args.get("lat"), request.args.get("lon")


@environmental_bp.get("/air-quality")
def get_air_quality():
    lat, lon = _resolve_coords()
    data, status = EnvironmentalService.fetch_air_quality(lat, lon)
    return jsonify(data), status


@environmental_bp.get("/weather")
def get_weather():
    lat, lon = _resolve_coords()
    data, status = EnvironmentalService.fetch_weather(lat, lon)
    return jsonify(data), status


@environmental_bp.get("/stations")
def get_stations():
    lat, lon = _resolve_coords()
    radius = request.args.get("radius", 25000)
    try:
        radius_int = int(radius)
    except ValueError:
        radius_int = 25000
    data, status = EnvironmentalService.fetch_openaq_stations(lat, lon, radius_int)
    return jsonify(data), status


@environmental_bp.get("/overview")
def get_overview():
    lat, lon = _resolve_coords()
    data, status = EnvironmentalService.get_combined_overview(lat, lon)
    return jsonify(data), status

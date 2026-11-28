from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from services import LocationService

location_bp = Blueprint("locations", __name__, url_prefix="/api/locations")


@location_bp.get("/default")
def get_default_example():
    return jsonify({
        "location": None,
        "message": "No default city is selected. Search for a location to load its environmental data.",
    }), 200


@location_bp.get("/search")
def search_cities():
    q = request.args.get("q", "")
    count = request.args.get("count", 8)
    try:
        count_int = int(count)
    except ValueError:
        count_int = 8
    payload, status = LocationService.search_cities(q, count_int)
    return jsonify(payload), status


@location_bp.get("/reverse")
def reverse_geocode():
    lat = request.args.get("lat")
    lon = request.args.get("lon")
    payload, status = LocationService.reverse_geocode(lat, lon)
    return jsonify(payload), status


@location_bp.get("/saved")
@jwt_required()
def get_saved_locations():
    user_id = int(get_jwt_identity())
    return jsonify({"saved_locations": LocationService.list_saved_locations(user_id)}), 200


@location_bp.post("/saved")
@jwt_required()
def add_saved_location():
    user_id = int(get_jwt_identity())
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({"error": "JSON request body is required."}), 400
    loc, err, status = LocationService.save_location(user_id, payload)
    if err:
        return jsonify({"error": err}), status
    return jsonify({"message": "Location saved.", "location": loc}), 201


@location_bp.delete("/saved/<int:location_id>")
@jwt_required()
def remove_saved_location(location_id: int):
    user_id = int(get_jwt_identity())
    ok, err, status = LocationService.delete_saved_location(user_id, location_id)
    if err:
        return jsonify({"error": err}), status
    return jsonify({"message": "Saved location deleted."}), 200

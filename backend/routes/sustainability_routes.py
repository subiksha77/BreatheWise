from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from services import SustainabilityService, EnvironmentalService, AuthService
from utils import validate_coordinates

sustainability_bp = Blueprint("sustainability", __name__, url_prefix="/api/sustainability")


@sustainability_bp.post("/compare")
@jwt_required()
def compare():
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return jsonify({"error": "JSON request body must be an object."}), 400
    ok, coords, error = validate_coordinates(body.get("lat"), body.get("lon"))
    if not ok:
        return jsonify({"error": error}), 400
    if not body.get("location_name"):
        return jsonify({"error": "Select a geocoded location before comparing travel alternatives."}), 400
    env_data, _ = EnvironmentalService.get_combined_overview(*coords)
    payload, status = SustainabilityService.compare_alternatives(body, env_data)
    return jsonify(payload), status


@sustainability_bp.post("/tips")
@jwt_required()
def tips():
    user_id = int(get_jwt_identity())
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return jsonify({"error": "JSON request body must be an object."}), 400
    ok, coords, error = validate_coordinates(body.get("lat"), body.get("lon"))
    if not ok:
        return jsonify({"error": error}), 400
    if not body.get("location_name"):
        return jsonify({"error": "Select a geocoded location before requesting recommendations."}), 400
    env_data, _ = EnvironmentalService.get_combined_overview(*coords)
    profile = AuthService.get_full_profile(user_id) or {}
    payload = SustainabilityService.get_ai_sustainability_tips(profile, env_data)
    return jsonify(payload), 200

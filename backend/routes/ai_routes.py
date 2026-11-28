from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from extensions import db
from models import ChatHistory
from services import GeminiService, EnvironmentalService
from utils import sanitize_text, validate_coordinates

ai_bp = Blueprint("ai", __name__, url_prefix="/api/ai")


def _get_env_payload():
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return None, None, None, {"error": "JSON request body must be an object."}, 400
    lat = request.args.get("lat", body.get("lat"))
    lon = request.args.get("lon", body.get("lon"))
    ok, coords, error = validate_coordinates(lat, lon)
    if not ok:
        return None, None, None, {"error": error}, 400
    location_name = request.args.get("location_name")
    if not location_name and request.is_json:
        location_name = body.get("location_name")
    location_name = sanitize_text(location_name, max_length=160)
    if not location_name:
        return None, None, None, {"error": "Select a geocoded location before requesting recommendations."}, 400
    env_data, _ = EnvironmentalService.get_combined_overview(*coords)
    return coords[0], coords[1], location_name, env_data, 200


@ai_bp.post("/daily-routine")
@jwt_required()
def daily_routine():
    user_id = int(get_jwt_identity())
    lat, lon, location_name, env_data, status = _get_env_payload()
    if status != 200:
        return jsonify(env_data), status
    payload, status = GeminiService.generate_daily_routine(user_id, location_name, lat, lon, env_data)
    return jsonify(payload), status


@ai_bp.post("/indoor-advisor")
@jwt_required()
def indoor_advisor():
    user_id = int(get_jwt_identity())
    lat, lon, location_name, env_data, status = _get_env_payload()
    if status != 200:
        return jsonify(env_data), status
    body = request.get_json(silent=True) or {}
    payload, status = GeminiService.generate_indoor_advice(
        user_id, location_name, lat, lon, env_data, body
    )
    return jsonify(payload), status


@ai_bp.post("/chat")
@jwt_required()
def chat():
    user_id = int(get_jwt_identity())
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return jsonify({"error": "JSON request body must be an object."}), 400
    if not body.get("message"):
        return jsonify({"error": "message is required."}), 400
    lat, lon, location_name, env_data, status = _get_env_payload()
    if status != 200:
        return jsonify(env_data), status
    payload, status = GeminiService.chat_with_assistant(
        user_id,
        body["message"],
        body.get("session_id"),
        location_name,
        env_data,
    )
    return jsonify(payload), status


@ai_bp.get("/chat/history")
@jwt_required()
def chat_history():
    user_id = int(get_jwt_identity())
    session_id = sanitize_text(request.args.get("session_id"), max_length=64)
    if not session_id:
        return jsonify({"error": "session_id is required."}), 400
    messages = (
        ChatHistory.query.filter_by(user_id=user_id, session_id=session_id)
        .order_by(ChatHistory.created_at.asc(), ChatHistory.id.asc())
        .limit(200)
        .all()
    )
    return jsonify({"session_id": session_id, "messages": [item.to_dict() for item in messages]}), 200


@ai_bp.delete("/chat/history/<session_id>")
@jwt_required()
def clear_chat_history(session_id: str):
    user_id = int(get_jwt_identity())
    session_id = sanitize_text(session_id, max_length=64)
    if not session_id:
        return jsonify({"error": "session_id is required."}), 400
    ChatHistory.query.filter_by(user_id=user_id, session_id=session_id).delete()
    db.session.commit()
    return jsonify({"message": "Chat history cleared."}), 200

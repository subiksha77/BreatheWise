from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from services import ImpactService, AlertService

impact_bp = Blueprint("impact", __name__, url_prefix="/api")


@impact_bp.get("/impact")
@jwt_required()
def impact_summary():
    user_id = int(get_jwt_identity())
    return jsonify(ImpactService.get_dashboard_summary(user_id)), 200


@impact_bp.get("/activities")
@jwt_required()
def activities():
    user_id = int(get_jwt_identity())
    return jsonify({
        "activities": ImpactService.get_dashboard_summary(user_id)["recent_activities"],
    }), 200


@impact_bp.post("/activities")
@jwt_required()
def create_activity():
    user_id = int(get_jwt_identity())
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return jsonify({"error": "JSON request body is required."}), 400
    payload, err, status = ImpactService.log_activity(user_id, body)
    if err:
        return jsonify({"error": err}), status
    return jsonify({"message": "Activity recorded.", "activity": payload}), status


@impact_bp.delete("/activities/<int:activity_id>")
@jwt_required()
def delete_activity(activity_id: int):
    user_id = int(get_jwt_identity())
    ok, err, status = ImpactService.delete_activity(user_id, activity_id)
    if err:
        return jsonify({"error": err}), status
    return jsonify({"message": "Activity deleted."}), status


@impact_bp.get("/alerts")
@jwt_required()
def alerts():
    user_id = int(get_jwt_identity())
    return jsonify({"alerts": AlertService.list_alerts(user_id)}), 200


@impact_bp.put("/alerts/<int:alert_id>/read")
@jwt_required()
def read_alert(alert_id: int):
    user_id = int(get_jwt_identity())
    if not AlertService.mark_read(user_id, alert_id):
        return jsonify({"error": "Alert not found."}), 404
    return jsonify({"message": "Alert marked as read."}), 200

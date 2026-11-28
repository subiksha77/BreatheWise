from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from services import AuthService

profile_bp = Blueprint("profile", __name__, url_prefix="/api")


@profile_bp.get("/profile")
@jwt_required()
def get_profile():
    user_id = int(get_jwt_identity())
    profile = AuthService.get_full_profile(user_id)
    if not profile:
        return jsonify({"error": "User not found."}), 404
    return jsonify(profile), 200


@profile_bp.put("/profile")
@jwt_required()
def update_profile():
    user_id = int(get_jwt_identity())
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({"error": "JSON request body is required."}), 400

    result, err, status = AuthService.update_profile(user_id, payload)
    if err:
        return jsonify({"error": err}), status
    return jsonify({"message": "Profile updated successfully.", **result}), 200


@profile_bp.get("/family")
@jwt_required()
def list_family():
    user_id = int(get_jwt_identity())
    profile = AuthService.get_full_profile(user_id)
    if not profile:
        return jsonify({"error": "User not found."}), 404
    return jsonify({"family_members": profile["family_members"]}), 200


@profile_bp.post("/family")
@jwt_required()
def add_family_member():
    user_id = int(get_jwt_identity())
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({"error": "JSON request body is required."}), 400

    member, err, status = AuthService.add_family_member(user_id, payload)
    if err:
        return jsonify({"error": err}), status
    return jsonify({"message": "Family member added.", "member": member}), 201


@profile_bp.put("/family/<int:member_id>")
@jwt_required()
def update_family_member(member_id: int):
    user_id = int(get_jwt_identity())
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({"error": "JSON request body is required."}), 400

    member, err, status = AuthService.update_family_member(user_id, member_id, payload)
    if err:
        return jsonify({"error": err}), status
    return jsonify({"message": "Family member updated.", "member": member}), 200


@profile_bp.delete("/family/<int:member_id>")
@jwt_required()
def delete_family_member(member_id: int):
    user_id = int(get_jwt_identity())
    ok, err, status = AuthService.delete_family_member(user_id, member_id)
    if err:
        return jsonify({"error": err}), status
    return jsonify({"message": "Family member removed."}), 200

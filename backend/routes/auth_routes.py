from flask import Blueprint, request, jsonify
from flask_jwt_extended import create_access_token, jwt_required, get_jwt_identity
from services import AuthService

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")


@auth_bp.post("/register")
def register():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({"error": "JSON request body is required."}), 400

    result, err, status = AuthService.register_user(payload)
    if err:
        return jsonify({"error": err}), status

    token = create_access_token(identity=str(result["user"]["id"]))
    return jsonify({
        "message": "Registration successful.",
        "access_token": token,
        "user": result["user"],
        "preferences": result["preferences"],
    }), 201


@auth_bp.post("/login")
def login():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({"error": "JSON request body is required."}), 400

    user, err, status = AuthService.authenticate_user(
        payload.get("email", ""),
        payload.get("password", ""),
    )
    if err:
        return jsonify({"error": err}), status

    token = create_access_token(identity=str(user.id))
    full_profile = AuthService.get_full_profile(user.id)
    return jsonify({
        "message": "Login successful.",
        "access_token": token,
        **full_profile,
    }), 200


@auth_bp.post("/logout")
@jwt_required()
def logout():
    return jsonify({"message": "Logged out successfully. Clear token on client."}), 200


@auth_bp.get("/me")
@jwt_required()
def me():
    user_id = int(get_jwt_identity())
    profile = AuthService.get_full_profile(user_id)
    if not profile:
        return jsonify({"error": "User not found."}), 404
    return jsonify(profile), 200

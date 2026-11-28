import os
import logging
from flask import Flask, jsonify
from flask_cors import CORS
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from config import Config, TestingConfig
from extensions import db, jwt
from models import *
from routes.auth_routes import auth_bp
from routes.profile_routes import profile_bp
from routes.location_routes import location_bp
from routes.environmental_routes import environmental_bp

logger = logging.getLogger(__name__)


def create_app(config_object=None):
    app = Flask(__name__)
    app.config.from_object(config_object or Config)

    is_production = os.getenv("APP_ENV", "development").lower() == "production"
    if not app.config.get("TESTING") and is_production:
        unsafe_values = {"dev-only-change-in-production", "dev-jwt-only-change-in-production"}
        secret_key = str(app.config.get("SECRET_KEY") or "").strip()
        jwt_secret_key = str(app.config.get("JWT_SECRET_KEY") or "").strip()
        if (
            len(secret_key) < 32
            or len(jwt_secret_key) < 32
            or secret_key in unsafe_values
            or jwt_secret_key in unsafe_values
            or secret_key == jwt_secret_key
        ):
            raise RuntimeError(
                "Set distinct SECRET_KEY and JWT_SECRET_KEY values of at least 32 characters before production startup."
            )
        cors_origins = app.config.get("CORS_ORIGINS", [])
        if (
            not os.getenv("CORS_ORIGINS", "").strip()
            or not cors_origins
            or any(not origin.startswith("https://") for origin in cors_origins)
        ):
            raise RuntimeError(
                "Set CORS_ORIGINS to the exact HTTPS frontend origin(s) before production startup."
            )
        if "*" in cors_origins:
            raise RuntimeError("Wildcard CORS origins are not allowed in production.")
        app.config["DEBUG"] = False

    CORS(app, resources={r"/api/*": {"origins": app.config["CORS_ORIGINS"]}}, supports_credentials=True)
    db.init_app(app)
    jwt.init_app(app)
    if "ssl" in app.config.get("SQLALCHEMY_ENGINE_OPTIONS", {}).get("connect_args", {}):
        logger.info("MySQL TLS certificate and hostname verification are enabled.")

    app.register_blueprint(auth_bp)
    app.register_blueprint(profile_bp)
    app.register_blueprint(location_bp)
    app.register_blueprint(environmental_bp)

    from routes.ai_routes import ai_bp
    from routes.sustainability_routes import sustainability_bp
    from routes.impact_routes import impact_bp
    app.register_blueprint(ai_bp)
    app.register_blueprint(sustainability_bp)
    app.register_blueprint(impact_bp)

    @app.get("/api/health")
    def health():
        try:
            db.session.execute(text("SELECT 1"))
        except SQLAlchemyError as exc:
            db.session.rollback()
            logger.error("Database health check failed; error_type=%s.", type(exc).__name__)
            return jsonify({"status": "unavailable", "database": "unavailable"}), 503
        return jsonify({"status": "ok", "database": "connected", "service": "BreatheWise"}), 200

    @app.errorhandler(404)
    def not_found(error):
        return jsonify({"error": "Resource not found."}), 404

    @app.errorhandler(500)
    def internal_error(error):
        logger.exception("Unhandled server error.", exc_info=error)
        return jsonify({"error": "An internal server error occurred."}), 500

    with app.app_context():
        try:
            db.create_all()
        except SQLAlchemyError as exc:
            logger.error("Database initialization failed; error_type=%s.", type(exc).__name__)
            raise

    return app


app = create_app()


if __name__ == "__main__":
    production = os.getenv("APP_ENV", "development").lower() == "production"
    app.run(
        host="0.0.0.0",
        port=int(os.getenv("PORT", "5000")),
        debug=not production and os.getenv("FLASK_DEBUG", "0") == "1",
    )

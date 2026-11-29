import os
import ssl
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import Mock, patch

import pytest
from sqlalchemy import create_engine
from sqlalchemy.exc import OperationalError

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))
os.environ.setdefault("TEST_DATABASE_URL", "sqlite:///:memory:")

from app import create_app
from config import (
    TestingConfig,
    build_mysql_uri,
    build_sqlalchemy_engine_options,
)
from extensions import db
from services import GeminiService
from services.environmental_service import EnvironmentalService
from services.sustainability_service import SustainabilityService


def test_gemini_client_uses_configured_timeout():
    app = create_app(TestingConfig)
    app.config.update(GEMINI_API_KEY="test-key", GEMINI_MODEL="gemini-3.8-flash", HTTP_TIMEOUT_SECONDS=7)
    with app.app_context(), patch("services.gemini_service.genai.Client") as client_factory:
        _, model = GeminiService._get_client()

    assert model == "gemini-3.8-flash"
    client_factory.assert_called_once()
    options = client_factory.call_args.kwargs["http_options"]
    assert options.timeout == 7000


@pytest.fixture()
def client():
    app = create_app(TestingConfig)
    app.config.update(TESTING=True)
    with app.app_context():
        db.drop_all()
        db.create_all()
        yield app.test_client()
        db.session.remove()
        db.drop_all()


def register_and_authenticate(client):
    response = client.post(
        "/api/auth/register",
        json={
            "name": "BreatheWise Tester",
            "email": "tester@example.com",
            "password": "SecurePass123",
            "city": "Trichy",
            "latitude": 10.7905,
            "longitude": 78.7047,
        },
    )
    assert response.status_code == 201
    return {"Authorization": f"Bearer {response.get_json()['access_token']}"}


def test_health_checks_database(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.get_json()["database"] == "connected"


def test_health_reports_database_failure_without_driver_message(client, caplog):
    driver_error = Exception(2003, "private connection details")
    database_error = OperationalError("SELECT 1", {}, driver_error)
    with patch.object(db.session, "execute", side_effect=database_error):
        response = client.get("/api/health")

    assert response.status_code == 503
    assert response.get_json() == {"status": "unavailable", "database": "unavailable"}
    assert "driver_error_code=2003" in caplog.text
    assert "private connection details" not in caplog.text


def test_api_root_returns_service_status(client):
    response = client.get("/api")
    assert response.status_code == 200
    assert response.get_json() == {
        "service": "BreatheWise",
        "status": "ok",
        "health": "/api/health",
    }


def test_mysql_database_url_uses_pymysql_driver(monkeypatch):
    monkeypatch.setenv(
        "DATABASE_URL",
        "mysql://dbuser:dbpass@db.example:4000/breathewise?ssl_verify_cert=true",
    )

    assert build_mysql_uri() == (
        "mysql+pymysql://dbuser:dbpass@db.example:4000/breathewise?ssl_verify_cert=true"
    )


def test_non_mysql_database_url_does_not_override_complete_mysql_settings(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql://postgres:ignored@db.example/breathewise")
    monkeypatch.setenv("DB_HOST", "mysql.example")
    monkeypatch.setenv("DB_PORT", "3306")
    monkeypatch.setenv("DB_NAME", "breathewise")
    monkeypatch.setenv("DB_USER", "breathewise_user")
    monkeypatch.setenv("DB_PASSWORD", "mysql-password")

    assert build_mysql_uri() == (
        "mysql+pymysql://breathewise_user:mysql-password@mysql.example:3306/"
        "breathewise?charset=utf8mb4"
    )


def test_invalid_database_url_without_complete_mysql_settings_fails_safely(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql://user:private@db.example/breathewise")
    for key in ("DB_HOST", "DB_PORT", "DB_NAME", "DB_USER", "DB_PASSWORD"):
        monkeypatch.delenv(key, raising=False)

    with pytest.raises(RuntimeError, match="DATABASE_URL must use MySQL") as error:
        build_mysql_uri()

    assert "private" not in str(error.value)


def test_production_requires_explicit_mysql_configuration(monkeypatch):
    monkeypatch.setenv("APP_ENV", "production")
    for key in ("DATABASE_URL", "DB_HOST", "DB_PORT", "DB_NAME", "DB_USER", "DB_PASSWORD"):
        monkeypatch.delenv(key, raising=False)

    with pytest.raises(RuntimeError, match="Production requires a valid MySQL"):
        build_mysql_uri()


def test_mysql_engine_options_require_verified_tls(monkeypatch):
    monkeypatch.delenv("DB_SSL_CA", raising=False)

    uri = "mysql+pymysql://db.example:4000/breathewise"
    options = build_sqlalchemy_engine_options(uri)
    tls_context = options["connect_args"]["ssl"]
    engine = create_engine(uri, **options)

    assert tls_context.verify_mode == ssl.CERT_REQUIRED
    assert tls_context.check_hostname is True
    assert engine.dialect.name == "mysql"
    assert engine.dialect.driver == "pymysql"
    engine.dispose()


def test_mysql_loopback_does_not_require_tls_without_a_ca(monkeypatch):
    monkeypatch.delenv("DB_SSL_CA", raising=False)

    options = build_sqlalchemy_engine_options(
        "mysql+pymysql://dbuser:dbpass@127.0.0.1:3306/breathewise"
    )

    assert "connect_args" not in options


def test_sqlite_engine_options_do_not_enable_mysql_tls():
    options = build_sqlalchemy_engine_options("sqlite:///:memory:")

    assert "connect_args" not in options


def test_production_requires_distinct_strong_secrets(monkeypatch):
    class InsecureProductionConfig:
        TESTING = False
        SECRET_KEY = "too-short"
        JWT_SECRET_KEY = "also-too-short"

    monkeypatch.setenv("APP_ENV", "production")

    with pytest.raises(RuntimeError, match="distinct SECRET_KEY and JWT_SECRET_KEY"):
        create_app(InsecureProductionConfig)


def test_production_cors_allows_configured_vercel_origin(monkeypatch):
    origin = "https://breathe-wise-five.vercel.app"
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("CORS_ORIGINS", origin)

    class ProductionConfig:
        TESTING = False
        SECRET_KEY = "s" * 40
        JWT_SECRET_KEY = "j" * 40
        CORS_ORIGINS = [origin]
        SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
        SQLALCHEMY_ENGINE_OPTIONS = {}

    app = create_app(ProductionConfig)
    response = app.test_client().options(
        "/api/health",
        headers={
            "Origin": origin,
            "Access-Control-Request-Method": "GET",
        },
    )

    assert response.headers["Access-Control-Allow-Origin"] == origin


def test_production_cors_includes_current_vercel_origin(monkeypatch):
    configured_origin = "https://breathewise.vercel.app"
    deployed_origin = "https://breathe-wise-five.vercel.app"
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("CORS_ORIGINS", configured_origin)

    class ProductionConfig:
        TESTING = False
        SECRET_KEY = "s" * 40
        JWT_SECRET_KEY = "j" * 40
        CORS_ORIGINS = [configured_origin]
        SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
        SQLALCHEMY_ENGINE_OPTIONS = {}

    app = create_app(ProductionConfig)
    response = app.test_client().options(
        "/api/health",
        headers={
            "Origin": deployed_origin,
            "Access-Control-Request-Method": "GET",
        },
    )

    assert response.headers["Access-Control-Allow-Origin"] == deployed_origin


def test_production_startup_does_not_create_database_tables(monkeypatch):
    origin = "https://breathe-wise-five.vercel.app"
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("CORS_ORIGINS", origin)

    class ProductionConfig:
        TESTING = False
        SECRET_KEY = "s" * 40
        JWT_SECRET_KEY = "j" * 40
        CORS_ORIGINS = [origin]
        SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
        SQLALCHEMY_ENGINE_OPTIONS = {}

    with patch("app.db.create_all") as create_all:
        app = create_app(ProductionConfig)

    create_all.assert_not_called()
    assert "db" in app.cli.commands


def test_registration_login_and_protected_profile(client):
    headers = register_and_authenticate(client)
    assert client.get("/api/profile", headers=headers).status_code == 200
    assert client.get("/api/profile").status_code == 401
    login = client.post(
        "/api/auth/login",
        json={"email": "tester@example.com", "password": "SecurePass123"},
    )
    assert login.status_code == 200
    assert login.get_json()["user"]["email"] == "tester@example.com"


def test_family_profile_create_update_and_delete(client):
    headers = register_and_authenticate(client)
    created = client.post(
        "/api/family",
        headers=headers,
        json={"name": "Ari", "age_group": "child", "activity_level": "moderate"},
    )
    assert created.status_code == 201
    member_id = created.get_json()["member"]["id"]
    updated = client.put(
        f"/api/family/{member_id}",
        headers=headers,
        json={"activity_level": "high", "sensitivity_category": "general_air_sensitivity"},
    )
    assert updated.status_code == 200
    assert updated.get_json()["member"]["activity_level"] == "high"
    assert client.delete(f"/api/family/{member_id}", headers=headers).status_code == 200
    assert client.get("/api/family", headers=headers).get_json()["family_members"] == []


def test_impact_activity_is_persisted_and_aggregated(client):
    headers = register_and_authenticate(client)
    created = client.post(
        "/api/activities",
        headers=headers,
        json={
            "category": "public_transport",
            "title": "Bus commute",
            "transport_mode": "public_bus",
            "replaced_mode": "petrol_car_solo",
            "distance_km": 10,
        },
    )
    assert created.status_code == 201
    assert created.get_json()["activity"]["estimated_co2_saved_kg"] > 0
    summary = client.get("/api/impact", headers=headers)
    assert summary.status_code == 200
    assert summary.get_json()["weekly"]["actions_completed"] == 1
    assert len(summary.get_json()["daily_trend"]) == 1
    activities = client.get("/api/activities", headers=headers)
    assert activities.status_code == 200
    assert activities.get_json()["activities"][0]["id"] == created.get_json()["activity"]["id"]


def test_impact_history_is_empty_until_an_activity_is_recorded(client):
    headers = register_and_authenticate(client)
    summary = client.get("/api/impact", headers=headers)
    assert summary.status_code == 200
    assert summary.get_json()["daily_trend"] == []


def test_registration_requires_geocoded_coordinates(client):
    response = client.post(
        "/api/auth/register",
        json={
            "name": "No Coordinates",
            "email": "no-coordinates@example.com",
            "password": "SecurePass123",
            "city": "Trichy",
        },
    )
    assert response.status_code == 400
    assert "geocoded city" in response.get_json()["error"].lower()


def test_environment_endpoints_require_selected_coordinates(client):
    headers = register_and_authenticate(client)
    for path in ("/api/environment/air-quality", "/api/environment/weather", "/api/environment/overview"):
        response = client.get(path, headers=headers)
        assert response.status_code == 400
        assert response.get_json().get("error") or response.get_json()["air_quality"].get("error")


def test_openaq_latest_readings_include_station_timestamp_units_and_freshness():
    app = create_app(TestingConfig)
    app.config["OPENAQ_API_KEY"] = "test-key"
    measured_at = (datetime.now(timezone.utc) - timedelta(minutes=10)).isoformat()
    locations_response = Mock(status_code=200)
    locations_response.json.return_value = {
        "results": [{
            "id": 123,
            "name": "Test station",
            "distance": 250,
            "coordinates": {"latitude": 10.79, "longitude": 78.70},
            "sensors": [{"id": 456, "parameter": {"name": "pm25", "displayName": "PM2.5", "units": "µg/m³"}}],
        }]
    }
    latest_response = Mock(status_code=200)
    latest_response.json.return_value = {
        "results": [{
            "sensorsId": 456,
            "value": 12.5,
            "datetime": {"utc": measured_at},
        }]
    }
    with app.app_context(), patch(
        "services.environmental_service.requests.get",
        side_effect=[locations_response, latest_response],
    ) as get:
        result, status = EnvironmentalService.fetch_openaq_stations(10.79, 78.70)

    measurement = result["stations"][0]["latest_measurements"][0]
    assert status == 200
    assert get.call_count == 2
    assert result["stations"][0]["observation_status"] == "available"
    assert measurement["parameter"] == "PM2.5"
    assert measurement["value"] == 12.5
    assert measurement["unit"] == "µg/m³"
    assert measurement["measured_at"] == measured_at
    assert measurement["freshness"] == "fresh"


def test_hourly_air_quality_forecast_aligns_to_local_provider_time():
    times = [f"2025-01-01T{hour:02d}:00" for hour in range(24)]
    times.extend(f"2025-01-02T{hour:02d}:00" for hour in range(24))
    hourly = {"time": times, "us_aqi": list(range(len(times)))}
    forecast = EnvironmentalService._extract_next_24h_aq(
        hourly, "2025-01-01T20:30", "Asia/Kolkata"
    )
    assert len(forecast) == 24
    assert forecast[0]["time"] == "2025-01-01T21:00"
    assert forecast[0]["us_aqi"] == 21


def test_daily_plan_only_recommends_forecast_windows_for_matching_day_period():
    plan = GeminiService._deterministic_daily_routine(
        "Trichy",
        {
            "us_aqi": 60,
            "pm2_5": 12.0,
            "temperature_c": 30.0,
            "forecast_24h_sample": [
                {"time": "2025-01-01T07:00", "us_aqi": 45},
                {"time": "2025-01-01T12:00", "us_aqi": 55},
                {"time": "2025-01-01T17:00", "us_aqi": 65},
                {"time": "2025-01-01T21:00", "us_aqi": 75},
            ],
        },
        {},
    )
    assert "07:00" in plan["morning"][0]["suggested_action"]
    assert "12:00" in plan["afternoon"][0]["suggested_action"]
    assert "17:00" in plan["evening"][0]["suggested_action"]
    assert "Avoid indoor smoke sources" in plan["night"][0]["suggested_action"]
    assert "21:00" not in plan["morning"][0]["suggested_action"]


def test_impact_transport_estimate_is_calculated_by_backend(client):
    headers = register_and_authenticate(client)
    response = client.post(
        "/api/activities",
        headers=headers,
        json={
            "category": "other",
            "title": "Electric vehicle trip",
            "transport_mode": "electric_vehicle",
            "replaced_mode": "petrol_car_solo",
            "distance_km": 10,
            "estimated_co2_saved_kg": 500,
        },
    )
    activity = response.get_json()["activity"]
    assert response.status_code == 201
    assert activity["estimated_co2_saved_kg"] == 1.23


def test_impact_energy_savings_require_documented_action(client):
    headers = register_and_authenticate(client)
    base_payload = {"category": "energy_saving", "title": "Energy-saving action"}
    missing_key = client.post("/api/activities", headers=headers, json=base_payload)
    unsupported_key = client.post(
        "/api/activities",
        headers=headers,
        json={**base_payload, "energy_action_key": "invented_action"},
    )
    supported_key = client.post(
        "/api/activities",
        headers=headers,
        json={**base_payload, "energy_action_key": "cold_wash_laundry", "estimated_co2_saved_kg": 500},
    )
    assert missing_key.status_code == 400
    assert unsupported_key.status_code == 400
    assert supported_key.status_code == 201
    assert supported_key.get_json()["activity"]["estimated_co2_saved_kg"] == 1.26


def test_ai_and_sustainability_reject_non_object_json(client):
    headers = register_and_authenticate(client)
    for path in ("/api/ai/chat", "/api/ai/daily-routine", "/api/sustainability/compare", "/api/sustainability/tips"):
        for body in (["not", "an", "object"], [], None):
            response = client.post(path, headers=headers, json=body)
            assert response.status_code == 400, path


def test_chat_history_is_scoped_to_authenticated_user(client):
    headers = register_and_authenticate(client)
    response = client.get(
        "/api/ai/chat/history",
        headers=headers,
        query_string={"session_id": "test-session"},
    )
    assert response.status_code == 200
    assert response.get_json()["messages"] == []
    assert client.delete(
        "/api/ai/chat/history/test-session",
        headers=headers,
    ).status_code == 200


def test_missing_key_chat_fallback_answers_common_air_quality_question():
    response = GeminiService._missing_key_chat_response(
        "What is PM2.5?",
        "Trichy",
        {
            "air_quality_current": {"us_aqi": 52, "pm2_5": 12.4},
            "weather_current": {"temperature_c": 30},
        },
    )
    assert "2.5 micrometres or smaller" in response
    assert "PM2.5**: 12.4" in response
    assert "GEMINI_API_KEY` is not configured" in response


def test_sustainability_ai_failure_returns_general_guidance():
    app = create_app(TestingConfig)
    app.config["GEMINI_API_KEY"] = "test-key"

    with app.app_context(), patch(
        "services.sustainability_service.genai.Client",
        side_effect=RuntimeError("AI provider unavailable"),
    ):
        response = SustainabilityService.get_ai_sustainability_tips({}, {})

    assert response["ai_available"] is False
    assert response["source"] == "general_guidance"
    assert "temporarily unavailable" in response["status_message"]
    assert response["tips"]

# BreatheWise

**Breathe Smarter. Live Healthier.**

BreatheWise is a full-stack environmental assistant for families. It combines atmospheric air-quality and weather forecasts with personalized routines, indoor-air guidance, sustainable travel estimates, family profiles, and an AI chat assistant.

> Open-Meteo air-quality values are model estimates/forecasts, not direct monitoring-station measurements. The displayed US AQI follows the US EPA scale and is not India's CPCB AQI. No live reading is fabricated when a source is unavailable.

## Features

- JWT registration, sign-in, profile settings, and protected user data.
- Open-Meteo CAMS air-quality model estimates and weather forecasts with provider timestamps, freshness, units, and explicit AQI-standard labels.
- Optional OpenAQ v3 nearby physical-station observations, shown separately from model output with per-reading timestamps and freshness.
- Open-Meteo city geocoding, browser geolocation, saved locations, and an interactive map.
- Personalized daily and indoor-air guidance using Gemini when configured, with clearly labeled evidence-based fallback guidance.
- Gemini chat with account-scoped persisted conversation history.
- Travel comparisons using documented transport factors and a MySQL-backed impact tracker.
- Family profile create, read, update, and delete workflows.
- Responsive dashboard, accessible form controls, mobile sidebar, and light/dark theme.

## Technology and architecture

- **Frontend:** React, Vite, React Router, Axios, Recharts, Leaflet / React Leaflet, Lucide.
- **Backend:** Flask, Flask-SQLAlchemy, Flask-JWT-Extended, Flask-CORS, PyMySQL.
- **Database:** MySQL 8+.
- **Environmental sources:** Open-Meteo geocoding, air-quality, and weather APIs; optional OpenAQ v3 station metadata and latest observations.
- **AI:** Google Gemini through the official `google-genai` Python SDK. Keys stay on the backend.

The React app calls a Flask REST API. Flask services validate requests, contact external APIs with configured timeouts, apply estimation rules, and persist authenticated user information in MySQL. The SQLAlchemy models correspond to the DDL in [`database/schema.sql`](database/schema.sql).

## Requirements

- Python 3.10+ (tested with Python 3.13).
- Node.js 20.19+ or 22.12+ (Vite 8 requires a recent Node version).
- MySQL 8+ reachable from the backend.
- Optional Gemini API key for hosted generative responses.
- Optional OpenAQ API key for nearby physical-station observations. Without it, the app clearly indicates that station observations are unavailable; Open-Meteo remains model output only.

## Configuration

1. Create a MySQL database and user. For example, use the MySQL command line:

   ```sql
   CREATE DATABASE urban_air_quality CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
   CREATE USER 'breathewise'@'localhost' IDENTIFIED BY 'use-a-strong-local-password';
   GRANT ALL PRIVILEGES ON urban_air_quality.* TO 'breathewise'@'localhost';
   ```

2. Apply the schema if you want to initialize it explicitly:

   ```powershell
   Get-Content database\schema.sql | mysql -u breathewise -p urban_air_quality
   ```

   Flask also calls SQLAlchemy `create_all()` at startup to create absent tables. It does not migrate existing columns; apply schema changes deliberately when upgrading an existing deployment.

3. Copy `backend\.env.example` to `backend\.env` and set `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`, `DB_NAME`, and strong random `SECRET_KEY` / `JWT_SECRET_KEY` values. Set `GEMINI_API_KEY` and `OPENAQ_API_KEY` if available. Do not commit `.env` files.

4. Copy `frontend\.env.example` to `frontend\.env.local` if the Flask API is not at `http://localhost:5000/api`.

The backend intentionally does not switch to in-memory SQLite when MySQL is missing. Startup will fail with a database connection error until its MySQL settings are valid. SQLite is used only by the automated test configuration.

## Install and run

From the project root, in PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item backend\.env.example backend\.env
# Edit backend\.env with your MySQL connection and optional API keys.
Set-Location backend
python app.py
```

In another PowerShell terminal:

```powershell
Set-Location frontend
npm.cmd install
Copy-Item .env.example .env.local
npm.cmd run dev
```

- Web app: <http://localhost:5173>
- API: <http://localhost:5000/api>
- API health (includes a live database check): <http://localhost:5000/api/health>

For production, serve the frontend build using a static host and run Flask behind a production WSGI server (for example, Gunicorn on Linux or Waitress on Windows). Set `APP_ENV=production` and strong secrets. Do not use Flask's development server in production.

## API reference

See [`API.md`](API.md) for routes, authentication, and example payloads.

## Testing

```powershell
Set-Location backend
python -m pytest -q
Set-Location ..\frontend
npm.cmd run build
npm.cmd run lint
```

Backend tests use an isolated in-memory SQLite database. This verifies application behavior, not MySQL availability or MySQL-specific deployment configuration.

## Screenshots

Add current dashboard and mobile screenshots here after capturing them from the configured app.

## Data and health guidance

- New accounts must search and select a geocoded city. Existing accounts without coordinates are prompted to select one; there is no universal city default.
- Open-Meteo supplies CAMS atmospheric model estimates/forecasts, not real-time ground-station measurements. The app labels it accordingly and shows the provider timestamp and freshness when available.
- Open-Meteo's displayed US AQI follows the US EPA scale; it is not India's CPCB AQI. OpenAQ station pollutant measurements use the station's reported units and timestamps and are never combined with model AQI as if they were the same data.
- Air and weather information is informational and is not a medical diagnosis or substitute for official local health advice.
- Missing provider values remain unavailable. Impact charts include only dates with actual logged activities; no historical environmental or activity values are fabricated.
- CO₂ results are estimates based on declared distance/mode and published factors; they represent an individual's estimated operational footprint, not measured emissions or a guaranteed city-wide AQI reduction.
- Optional third-party services can be unavailable, rate limited, or unconfigured. The UI displays unavailable/configuration states rather than inventing measurements.

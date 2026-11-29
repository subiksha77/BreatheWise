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

   The application does not create or alter tables at startup. Use Flask-Migrate to apply the checked-in migrations; the initial migration creates missing tables without dropping or rewriting existing tables.

3. Copy `backend\.env.example` to `backend\.env` and set `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`, `DB_NAME`, and strong random `SECRET_KEY` / `JWT_SECRET_KEY` values. Set `GEMINI_API_KEY` and `OPENAQ_API_KEY` if available. Do not commit `.env` files.

4. Copy `frontend\.env.example` to `frontend\.env.local` for the deployed Render API, or set `VITE_API_BASE_URL=http://localhost:5000/api` for local development.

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

## Deployment configuration

The project has no Render manifest. The existing Render URL is `https://breathewise-axxi.onrender.com`, as recorded in `frontend\.env.example`. The Flask application is exported as `app` from `backend\app.py`; there is no `main.py`.

Configure the Render web service with:

- Root Directory: `backend`
- Python runtime: Python 3.13 (the project is tested with Python 3.13)
- Build Command: `pip install -r requirements.txt`
- Start Command: `flask --app app db upgrade && gunicorn app:app --bind 0.0.0.0:$PORT`
- Health Check Path: `/api/health`

Set these Render environment variables (database and API credentials must be entered as secrets in Render, not committed):

- `APP_ENV=production`
- `DATABASE_URL=mysql+pymysql://<user>:<password>@<host>:<port>/<database>?charset=utf8mb4` (or configure `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`, and `DB_NAME`; this app is configured for MySQL)
- `SECRET_KEY` and `JWT_SECRET_KEY`: separate, random values of at least 32 characters
- `CORS_ORIGINS=https://breathe-wise-five.vercel.app`
- Optional: `DB_SSL_CA` for a remote MySQL provider whose CA is not in the system store; `GEMINI_API_KEY`, `GEMINI_MODEL`, and `OPENAQ_API_KEY`
- Optional: `HTTP_TIMEOUT_SECONDS` (defaults to `12`)

Set the Vercel project environment variable `VITE_API_BASE_URL=https://breathewise-axxi.onrender.com/api` for Production (and Preview if those builds should reach this backend), then redeploy Vercel. The frontend accepts a base URL with or without the trailing `/api` and normalizes it to exactly one `/api` prefix. Do not use `*` in production CORS settings.

For MySQL, a valid MySQL `DATABASE_URL` takes precedence. If it is malformed, incomplete, or uses a different database engine, a complete `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, and `DB_PASSWORD` configuration is used instead; without either valid configuration, startup fails with a safe configuration error. Remote MySQL connections use verified TLS with the system CA store or `DB_SSL_CA`. Loopback MySQL (`localhost`, `127.0.0.1`, or `::1`) does not use TLS unless `DB_SSL_CA` is explicitly set. Connection-pool pre-ping and recycling remain enabled.

The Render migration command runs before Gunicorn starts; `flask db upgrade` applies pending migrations and does not invoke destructive migration downgrades. Back up the database before deploying schema changes. Never use Flask's development server in production.

## API reference

See [`API.md`](API.md) for routes, authentication, and example payloads.

## Testing

```powershell
python -m pytest -q
Set-Location frontend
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

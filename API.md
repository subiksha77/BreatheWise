# BreatheWise API

Local base URL: `http://localhost:5000/api`

Production base URL: `https://breathewise-axxi.onrender.com/api`

Protected endpoints require `Authorization: Bearer <access_token>`. Public environmental and city-search endpoints do not require a login. JSON request bodies use `Content-Type: application/json`.

`GET /api` returns the API service status. `GET /api/health` checks the database connection.

## Health and environmental data

| Method | Path | Purpose |
|---|---|---|
| GET | `/health` | API status and database connection check |
| GET | `/environment/overview?lat=10.7905&lon=78.7047` | Combined air quality, weather, and optional OpenAQ station observations |
| GET | `/environment/air-quality?lat=...&lon=...` | Open-Meteo current model values and hourly forecast |
| GET | `/environment/weather?lat=...&lon=...` | Current weather and forecast context |
| GET | `/environment/stations?lat=...&lon=...&radius=25000` | Nearby OpenAQ v3 station metadata and latest observations; requires an API key |

Environmental endpoints require explicit `lat` and `lon` coordinates; they never select a city implicitly. Open-Meteo air-quality responses identify `data_type: model_forecast`, include provider timestamps/freshness, and describe the US EPA AQI scale. Open-Meteo weather is also forecast/model data. OpenAQ station observations are separate records with units, observation timestamps, and freshness; they are not an AQI scale. Without an `OPENAQ_API_KEY`, physical-station observations are reported as unavailable.

## Authentication and profile

| Method | Path | Purpose |
|---|---|---|
| POST | `/auth/register` | Register `{ "name", "email", "password", "city", "latitude", "longitude" }` after selecting a geocoder result |
| POST | `/auth/login` | Sign in with `{ "email", "password" }` |
| POST | `/auth/logout` | Authenticated client sign-out acknowledgement |
| GET | `/auth/me` | Current authenticated account |
| GET / PUT | `/profile` | Read or update user details and nested `preferences` |

## Family and locations

| Method | Path | Purpose |
|---|---|---|
| GET | `/family` | List the signed-in user's family profiles |
| POST | `/family` | Add a profile with name, age group, activity level, and general sensitivity preference |
| PUT / DELETE | `/family/{member_id}` | Update or remove an owned profile |
| GET | `/locations/default` | Returns an explicit no-location-selected response; the app has no universal default city |
| GET | `/locations/search?q=...` | Open-Meteo city search |
| GET | `/locations/reverse?lat=...&lon=...` | Reverse geocode coordinates |
| GET / POST | `/locations/saved` | List or save an authenticated user's locations |
| DELETE | `/locations/saved/{location_id}` | Remove an owned saved location |

## AI

| Method | Path | Purpose |
|---|---|---|
| POST | `/ai/daily-routine` | Create the day's personalized time-of-day routine |
| POST | `/ai/indoor-advisor` | Create indoor-air recommendations. Optional body includes `purifier_available` and `ventilation_type` |
| POST | `/ai/chat` | Send `{ "message", "session_id?", "location_name?", "lat?", "lon?" }` |
| GET | `/ai/chat/history?session_id=...` | Read up to 200 messages for the signed-in user's session |
| DELETE | `/ai/chat/history/{session_id}` | Clear only the signed-in user's conversation |

Gemini is configured by `GEMINI_API_KEY` and `GEMINI_MODEL` in the backend environment. Daily and indoor routes provide transparent deterministic guidance when Gemini is unconfigured or unavailable. Chat indicates when Gemini is unavailable and avoids inventing environmental values.

## Sustainable living and impact

| Method | Path | Purpose |
|---|---|---|
| POST | `/sustainability/compare` | Compare `{ "distance_km", "baseline_mode", "lat", "lon", "location_name" }` against transport alternatives and available air-quality context |
| POST | `/sustainability/tips` | `{ "lat", "lon", "location_name" }`; sustainable tips use available environmental context |
| GET | `/impact` | Weekly/monthly/all-time totals, trend, badges, challenges, and recent activities |
| GET / POST | `/activities` | List recent activities as `{ "activities": [...] }` or record a validated activity |
| DELETE | `/activities/{activity_id}` | Remove an owned activity and refresh impact aggregates |
| GET | `/alerts` | List the user's saved pollution alerts |
| PUT | `/alerts/{alert_id}/read` | Mark an owned alert as read |

Activity CO₂e savings are calculated by the backend, not accepted from client-submitted estimates. The impact trend contains only dates with recorded activities; an empty history returns an empty trend. Travel actions require a supported transport mode, replaced mode, and distance. `energy_saving` actions require one of `led_lighting_day`, `ac_thermostat_shift`, `cold_wash_laundry`, or `unplug_standby` as `energy_action_key`; other action types are recorded without a CO₂e estimate unless a documented calculation is added.

## Common errors

Errors use JSON such as `{ "error": "Latitude must be between -90 and 90." }`. Validation errors are generally HTTP 400, unauthenticated requests are HTTP 401, and upstream API errors can return HTTP 502/504. Missing optional API credentials are reported in feature responses.

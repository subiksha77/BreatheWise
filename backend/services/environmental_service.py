import logging
import math
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from typing import Tuple, Optional
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
import requests
from flask import current_app
from utils import (
    validate_coordinates,
    classify_us_aqi,
    classify_european_aqi,
    describe_wmo_weather_code,
    CPCBAQICalculator,
)

logger = logging.getLogger(__name__)


class EnvironmentalService:
    OPEN_METEO_AQ_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"
    OPEN_METEO_WEATHER_URL = "https://api.open-meteo.com/v1/forecast"
    OPENAQ_LOCATIONS_URL = "https://api.openaq.org/v3/locations"

    @staticmethod
    def _hourly_average(hourly: dict, field: str, hours: int, timezone_name: str = "UTC") -> Tuple[Optional[float], int]:
        values = hourly.get(field) or []
        times = hourly.get("time") or []
        if not values:
            return None, 0
        valid = []
        for index, value in enumerate(values[:len(times) or len(values)]):
            if index >= len(times):
                break
            if value is None:
                continue
            try:
                number = float(value)
            except (TypeError, ValueError):
                continue
            if number >= 0:
                valid.append(number)
        recent = valid[-hours:] if hours > 0 else valid
        if not recent:
            return None, 0
        return sum(recent) / len(recent), len(recent)

    @staticmethod
    def _freshness(timestamp: Optional[str], timezone_name: str = "UTC") -> dict:
        if not timestamp:
            return {"status": "unavailable", "age_minutes": None}
        try:
            measured_at = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
            if measured_at.tzinfo is None:
                try:
                    measured_at = measured_at.replace(tzinfo=ZoneInfo(timezone_name))
                except ZoneInfoNotFoundError:
                    measured_at = measured_at.replace(tzinfo=timezone.utc)
            age_minutes = (datetime.now(timezone.utc) - measured_at.astimezone(timezone.utc)).total_seconds() / 60
        except (ValueError, TypeError):
            return {"status": "unavailable", "age_minutes": None}
        if age_minutes < -60:
            status = "timestamp_in_future"
        elif age_minutes <= 180:
            status = "fresh"
        elif age_minutes <= 1440:
            status = "delayed"
        else:
            status = "stale"
        return {"status": status, "age_minutes": max(0, round(age_minutes))}

    @staticmethod
    def fetch_air_quality(lat, lon) -> Tuple[dict, int]:
        ok, coords, err = validate_coordinates(lat, lon)
        if not ok:
            return {"available": False, "error": err}, 400

        lat_f, lon_f = coords
        timeout = (10, 15)
        params = {
            "latitude": lat_f,
            "longitude": lon_f,
            "current": "us_aqi,european_aqi,pm10,pm2_5,nitrogen_dioxide,ozone,carbon_monoxide,sulphur_dioxide",
            "hourly": "us_aqi,european_aqi,pm10,pm2_5,nitrogen_dioxide,ozone,carbon_monoxide,sulphur_dioxide",
            "forecast_days": 2,
            "timezone": "auto",
        }
        try:
            resp = requests.get(EnvironmentalService.OPEN_METEO_AQ_URL, params=params, timeout=timeout)
            if resp.status_code == 429:
                return {
                    "available": False,
                    "error": "Air quality API rate limit reached. Please retry in a moment.",
                    "data_type": "model_forecast",
                }, 429
            resp.raise_for_status()
            data = resp.json()

            current = data.get("current") or {}
            units = data.get("current_units") or {}
            hourly = data.get("hourly") or {}
            timezone_name = data.get("timezone") or "UTC"

            us_aqi = current.get("us_aqi")
            eaqi = current.get("european_aqi")

            forecast_24h = EnvironmentalService._extract_next_24h_aq(hourly, current.get("time"), timezone_name)
            current_values = {
                "us_aqi": us_aqi,
                "european_aqi": eaqi,
                "pm2_5": current.get("pm2_5"),
                "pm10": current.get("pm10"),
                "ozone": current.get("ozone"),
                "nitrogen_dioxide": current.get("nitrogen_dioxide"),
                "carbon_monoxide": current.get("carbon_monoxide"),
                "sulphur_dioxide": current.get("sulphur_dioxide"),
            }
            last_updated = current.get("time")

            pm25_avg, pm25_hours = EnvironmentalService._hourly_average(hourly, "pm2_5", 24, timezone_name)
            pm10_avg, pm10_hours = EnvironmentalService._hourly_average(hourly, "pm10", 24, timezone_name)
            no2_avg, no2_hours = EnvironmentalService._hourly_average(hourly, "nitrogen_dioxide", 24, timezone_name)
            so2_avg, so2_hours = EnvironmentalService._hourly_average(hourly, "sulphur_dioxide", 24, timezone_name)
            o3_avg, o3_hours = EnvironmentalService._hourly_average(hourly, "ozone", 8, timezone_name)
            co_avg, co_hours = EnvironmentalService._hourly_average(hourly, "carbon_monoxide", 8, timezone_name)
            co_avg = CPCBAQICalculator.convert_units("co", co_avg, "µg/m³") if co_avg is not None else None

            cpcb_pollutants = {
                "pm2_5": pm25_avg,
                "pm10": pm10_avg,
                "no2": no2_avg,
                "so2": so2_avg,
                "o3": o3_avg,
                "co": co_avg,
                "nh3": None,
                "pb": None,
            }
            cpcb_availability = {
                "pm2_5": pm25_hours,
                "pm10": pm10_hours,
                "no2": no2_hours,
                "so2": so2_hours,
                "o3": o3_hours,
                "co": co_hours,
                "nh3": 0,
                "pb": 0,
            }
            cpcb_result = CPCBAQICalculator.calculate_cpcb_aqi(
                pollutants=cpcb_pollutants,
                data_availability=cpcb_availability,
                source_type='model_estimate'
            )
            station_data, _ = EnvironmentalService.fetch_openaq_stations(lat_f, lon_f)
            station_cpcb = station_data.get("cpcb_aqi")
            if station_cpcb:
                cpcb_result = station_cpcb

            return {
                "available": any(value is not None for value in current_values.values()),
                "availability_status": "available" if any(value is not None for value in current_values.values()) else "unavailable",
                "latitude": data.get("latitude", lat_f),
                "longitude": data.get("longitude", lon_f),
                "timezone": timezone_name,
                "data_type": "model_forecast",
                "freshness": EnvironmentalService._freshness(last_updated, timezone_name),
                "source_attribution": "Open-Meteo Air Quality API (CAMS Global Atmospheric Model / Forecast)",
                "source_disclaimer": (
                    "Values from Open-Meteo are atmospheric model analyses and forecasts, not direct ground station measurements. "
                    "US AQI uses the US EPA scale and is NOT India's official CPCB AQI."
                ),
                "last_updated": last_updated,
                "current": {
                    "us_aqi": us_aqi,
                    "us_aqi_classification": classify_us_aqi(us_aqi),
                    "european_aqi": eaqi,
                    "european_aqi_classification": classify_european_aqi(eaqi),
                    "pm2_5": current.get("pm2_5"),
                    "pm10": current.get("pm10"),
                    "ozone": current.get("ozone"),
                    "nitrogen_dioxide": current.get("nitrogen_dioxide"),
                    "carbon_monoxide": current.get("carbon_monoxide"),
                    "sulphur_dioxide": current.get("sulphur_dioxide"),
                },
                "units": {
                    "pm2_5": units.get("pm2_5", "μg/m³"),
                    "pm10": units.get("pm10", "μg/m³"),
                    "ozone": units.get("ozone", "μg/m³"),
                    "nitrogen_dioxide": units.get("nitrogen_dioxide", "μg/m³"),
                    "carbon_monoxide": units.get("carbon_monoxide", "μg/m³"),
                    "sulphur_dioxide": units.get("sulphur_dioxide", "μg/m³"),
                },
                "forecast_24h": forecast_24h,
                "cpcb_aqi": cpcb_result,  # Indian National AQI calculation
                "monitoring_stations": station_data,
            }, 200
        except requests.Timeout:
            logger.warning("Open-Meteo Air Quality timeout for (%s, %s)", lat_f, lon_f)
            return {
                "available": False,
                "error": "Air quality forecast service timed out.",
                "data_type": "model_forecast",
            }, 504
        except requests.RequestException as exc:
            logger.error("Open-Meteo Air Quality error: %s", exc)
            return {
                "available": False,
                "error": "Unable to retrieve air quality data from Open-Meteo.",
                "data_type": "model_forecast",
            }, 502

    @staticmethod
    def _extract_next_24h_aq(hourly: dict, current_time_str: Optional[str], timezone_name: str = "UTC") -> list:
        times = hourly.get("time") or []
        if not times or not current_time_str:
            return []

        try:
            current_dt = datetime.fromisoformat(current_time_str.replace("Z", "+00:00"))
            if current_dt.tzinfo is None:
                try:
                    current_dt = current_dt.replace(tzinfo=ZoneInfo(timezone_name))
                except ZoneInfoNotFoundError:
                    current_dt = current_dt.replace(tzinfo=timezone.utc)
            start_idx = next(
                (
                    i for i, time_value in enumerate(times)
                    if datetime.fromisoformat(time_value.replace("Z", "+00:00")).replace(
                        tzinfo=ZoneInfo(timezone_name)
                    ) >= current_dt
                ),
                None,
            )
        except (ValueError, TypeError, ZoneInfoNotFoundError):
            return []
        if start_idx is None:
            return []

        end_idx = min(start_idx + 24, len(times))
        result = []
        us_aqis = hourly.get("us_aqi") or []
        eaqis = hourly.get("european_aqi") or []
        pm25s = hourly.get("pm2_5") or []
        pm10s = hourly.get("pm10") or []
        o3s = hourly.get("ozone") or []
        no2s = hourly.get("nitrogen_dioxide") or []

        for idx in range(start_idx, end_idx):
            result.append(
                {
                    "time": times[idx],
                    "hour_label": times[idx][11:16] if len(times[idx]) >= 16 else times[idx],
                    "us_aqi": us_aqis[idx] if idx < len(us_aqis) else None,
                    "european_aqi": eaqis[idx] if idx < len(eaqis) else None,
                    "pm2_5": pm25s[idx] if idx < len(pm25s) else None,
                    "pm10": pm10s[idx] if idx < len(pm10s) else None,
                    "ozone": o3s[idx] if idx < len(o3s) else None,
                    "nitrogen_dioxide": no2s[idx] if idx < len(no2s) else None,
                }
            )
        return result

    @staticmethod
    def fetch_weather(lat, lon) -> Tuple[dict, int]:
        ok, coords, err = validate_coordinates(lat, lon)
        if not ok:
            return {"available": False, "error": err}, 400

        lat_f, lon_f = coords
        timeout = (10, 15)
        params = {
            "latitude": lat_f,
            "longitude": lon_f,
            "current": "temperature_2m,relative_humidity_2m,apparent_temperature,wind_speed_10m,wind_direction_10m,weather_code,precipitation",
            "hourly": "temperature_2m,relative_humidity_2m,wind_speed_10m",
            "forecast_days": 2,
            "timezone": "auto",
        }
        try:
            resp = requests.get(EnvironmentalService.OPEN_METEO_WEATHER_URL, params=params, timeout=timeout)
            if resp.status_code == 429:
                return {"available": False, "error": "Weather API rate limit reached."}, 429
            resp.raise_for_status()
            data = resp.json()

            current = data.get("current") or {}
            units = data.get("current_units") or {}
            weather_code = current.get("weather_code")

            current_values = {
                "temperature_c": current.get("temperature_2m"),
                "apparent_temperature_c": current.get("apparent_temperature"),
                "humidity_percent": current.get("relative_humidity_2m"),
                "wind_speed_kmh": current.get("wind_speed_10m"),
                "wind_direction_deg": current.get("wind_direction_10m"),
                "precipitation_mm": current.get("precipitation"),
            }
            last_updated = current.get("time")
            return {
                "available": any(value is not None for value in current_values.values()),
                "availability_status": "available" if any(value is not None for value in current_values.values()) else "unavailable",
                "latitude": data.get("latitude", lat_f),
                "longitude": data.get("longitude", lon_f),
                "timezone": data.get("timezone", "UTC"),
                "data_type": "weather_forecast",
                "freshness": EnvironmentalService._freshness(last_updated, data.get("timezone") or "UTC"),
                "source_attribution": "Open-Meteo Weather Forecast API",
                "last_updated": last_updated,
                "current": {
                    "temperature_c": current.get("temperature_2m"),
                    "apparent_temperature_c": current.get("apparent_temperature"),
                    "humidity_percent": current.get("relative_humidity_2m"),
                    "wind_speed_kmh": current.get("wind_speed_10m"),
                    "wind_direction_deg": current.get("wind_direction_10m"),
                    "precipitation_mm": current.get("precipitation"),
                    "weather_code": weather_code,
                    "weather_description": describe_wmo_weather_code(weather_code),
                },
                "units": {
                    "temperature": units.get("temperature_2m", "°C"),
                    "humidity": units.get("relative_humidity_2m", "%"),
                    "wind_speed": units.get("wind_speed_10m", "km/h"),
                },
            }, 200
        except requests.Timeout:
            logger.warning("Open-Meteo Weather timeout for (%s, %s)", lat_f, lon_f)
            return {"available": False, "error": "Weather service timed out."}, 504
        except requests.RequestException as exc:
            logger.error("Open-Meteo Weather error: %s", exc)
            return {"available": False, "error": "Unable to retrieve weather data."}, 502

    @staticmethod
    def _fetch_sensor_hours(sensor_id: int, headers: dict, timeout: tuple) -> list:
        try:
            response = requests.get(
                f"https://api.openaq.org/v3/sensors/{sensor_id}/hours",
                headers=headers,
                params={"limit": 24},
                timeout=timeout,
            )
            if response.status_code != 200:
                return []
            return response.json().get("results") or []
        except requests.RequestException:
            return []

    @staticmethod
    def _convert_station_pollutant(parameter_name: str, unit: str, value: float) -> Tuple[Optional[float], str]:
        name = (parameter_name or "").lower()
        unit_lower = (unit or "").lower().replace("μ", "µ")
        if name in ("co", "carbon_monoxide"):
            if "ppb" in unit_lower:
                return value * 0.001145, "mg/m³"
            if "ppm" in unit_lower:
                return value * 1.145, "mg/m³"
            if "µg/m" in unit_lower or "ug/m" in unit_lower:
                return value / 1000.0, "mg/m³"
            return value, "mg/m³"
        if "ppb" in unit_lower:
            factors = {"no2": 1.88, "so2": 2.62, "o3": 1.96, "nh3": 0.707}
            factor = factors.get(name)
            return (value * factor if factor is not None else None), "µg/m³"
        if "ppm" in unit_lower:
            factors = {"no2": 1880.0, "so2": 2620.0, "o3": 1960.0, "nh3": 707.0}
            factor = factors.get(name)
            return (value * factor if factor is not None else None), "µg/m³"
        return value, "µg/m³"

    @staticmethod
    def fetch_openaq_stations(lat, lon, radius_m: int = 25000) -> Tuple[dict, int]:
        ok, coords, err = validate_coordinates(lat, lon)
        if not ok:
            return {"available": False, "stations": [], "error": err}, 400

        lat_f, lon_f = coords
        api_key = current_app.config.get("OPENAQ_API_KEY", "")
        if not api_key:
            return {
                "available": False,
                "data_type": "ground_monitoring_station",
                "source_attribution": "OpenAQ v3 Monitoring Network",
                "stations": [],
                "message": (
                    "Ground monitoring station data via OpenAQ v3 requires an OPENAQ_API_KEY in backend/.env. "
                    "Atmospheric forecast readings from Open-Meteo remain available above."
                ),
            }, 200

        timeout = (10, 15)
        headers = {"X-API-Key": api_key, "Accept": "application/json"}
        params = {
            "coordinates": f"{lat_f},{lon_f}",
            "radius": min(max(int(radius_m), 1000), 25000),
            "limit": 8,
        }
        try:
            resp = requests.get(
                EnvironmentalService.OPENAQ_LOCATIONS_URL,
                headers=headers,
                params=params,
                timeout=timeout,
            )
            if resp.status_code in (401, 403):
                return {
                    "available": False,
                    "data_type": "ground_monitoring_station",
                    "source_attribution": "OpenAQ v3 Monitoring Network",
                    "stations": [],
                    "message": "OpenAQ API key is invalid or unauthorized. Please verify OPENAQ_API_KEY.",
                }, 200
            if resp.status_code == 429:
                return {
                    "available": False,
                    "data_type": "ground_monitoring_station",
                    "stations": [],
                    "message": "OpenAQ rate limit exceeded. Try again shortly.",
                }, 200
            resp.raise_for_status()
            payload = resp.json()
            results = [
                loc for loc in (payload.get("results") or [])
                if not (loc.get("provider") or {}).get("name")
                or (loc.get("provider") or {}).get("name", "").upper() in ("CPCB", "TNPCB", "CAAQM")
            ]
            results = sorted(
                results,
                key=lambda item: item.get("distance") if item.get("distance") is not None else float("inf"),
            )[:1]

            stations = []
            cpcb_averages = {}
            cpcb_availability = {}
            cpcb_station = None
            cpcb_last_updated = None
            stale_cpcb_station = None
            for loc in sorted(results, key=lambda item: item.get("distance") if item.get("distance") is not None else float("inf")):
                coords_obj = loc.get("coordinates") or {}
                sensors = loc.get("sensors") or []
                parameters = [
                    (s.get("parameter") or {}).get("displayName") or (s.get("parameter") or {}).get("name")
                    for s in sensors
                    if s.get("parameter")
                ]
                station = {
                        "id": loc.get("id"),
                        "name": loc.get("name") or "Monitoring Station",
                        "locality": loc.get("locality") or "",
                        "country": (loc.get("country") or {}).get("name", ""),
                        "latitude": coords_obj.get("latitude"),
                        "longitude": coords_obj.get("longitude"),
                        "distance_m": loc.get("distance"),
                        "is_monitor": loc.get("isMonitor", True),
                        "provider": (loc.get("provider") or {}).get("name", "OpenAQ Partner"),
                        "parameters": [p for p in parameters if p],
                        "datetime_last": (loc.get("datetimeLast") or {}).get("utc"),
                        "latest_measurements": [],
                        "observation_status": "not_requested",
                    }
                station["observation_status"] = "no_recent_measurements"
                parameter_mapping = {
                    "pm25": "pm2_5",
                    "pm2.5": "pm2_5",
                    "pm10": "pm10",
                    "no2": "no2",
                    "so2": "so2",
                    "co": "co",
                    "o3": "o3",
                    "nh3": "nh3",
                    "pb": "pb",
                    "lead": "pb",
                }
                station_averages = {}
                station_availability = {}
                station_last_updated = None
                supported_sensors = []
                for sensor in sensors:
                    parameter = sensor.get("parameter") or {}
                    raw_name = str(parameter.get("name") or "").lower()
                    pollutant = parameter_mapping.get(raw_name)
                    if pollutant is None:
                        continue
                    supported_sensors.append((sensor, parameter, raw_name, pollutant))

                with ThreadPoolExecutor(max_workers=6) as executor:
                    histories = list(executor.map(
                        lambda entry: EnvironmentalService._fetch_sensor_hours(
                            entry[0].get("id"), headers, timeout
                        ),
                        supported_sensors,
                    ))

                for (sensor, parameter, raw_name, pollutant), hours in zip(supported_sensors, histories):
                    valid_values = []
                    for item in hours:
                        if item.get("flagInfo", {}).get("hasFlags"):
                            continue
                        value = item.get("value")
                        if value is None:
                            continue
                        try:
                            value = float(value)
                        except (TypeError, ValueError):
                            continue
                        if not math.isfinite(value) or value < 0:
                            continue
                        period = item.get("period") or {}
                        timestamp = (period.get("datetimeTo") or {}).get("utc")
                        if not timestamp:
                            datetime_payload = item.get("datetime") or item.get("date") or {}
                            if isinstance(datetime_payload, dict):
                                timestamp = datetime_payload.get("utc") or datetime_payload.get("local")
                        if timestamp and (station_last_updated is None or timestamp > station_last_updated):
                            station_last_updated = timestamp
                        converted, converted_unit = EnvironmentalService._convert_station_pollutant(
                            raw_name,
                            parameter.get("units") or "",
                            value,
                        )
                        if converted is not None:
                            valid_values.append(converted)
                            display_names = {
                                "pm2_5": "PM2.5",
                                "pm10": "PM10",
                                "no2": "NO2",
                                "so2": "SO2",
                                "co": "CO",
                                "o3": "O3",
                                "nh3": "NH3",
                                "pb": "Pb",
                            }
                            station["latest_measurements"].append({
                                "parameter": display_names.get(pollutant, pollutant),
                                "value": round(converted, 3),
                                "unit": converted_unit,
                                "measured_at": timestamp,
                                "freshness": EnvironmentalService._freshness(timestamp, loc.get("timezone") or "UTC")["status"],
                                "age_minutes": EnvironmentalService._freshness(timestamp, loc.get("timezone") or "UTC")["age_minutes"],
                                "data_type": "ground_monitoring_observation",
                                "source_attribution": f"{station['provider']} via OpenAQ v3",
                            })
                    station_availability[pollutant] = len(valid_values)
                    if valid_values:
                        averaging_hours = 8 if pollutant in ("co", "o3") else 24
                        recent = valid_values[-averaging_hours:]
                        station_averages[pollutant] = sum(recent) / len(recent)
                station["latest_measurements"].sort(
                    key=lambda measurement: measurement["measured_at"] or "",
                    reverse=True,
                )
                if station["latest_measurements"]:
                    station["observation_status"] = "available"
                if (
                    cpcb_station is None
                    and station.get("provider", "").upper() == "CPCB"
                    and len([key for key, count in station_availability.items() if count >= 16]) >= 3
                    and any(key in station_availability for key in ("pm2_5", "pm10"))
                ):
                    stale = True
                    if station_last_updated:
                        try:
                            measured_at = datetime.fromisoformat(station_last_updated.replace("Z", "+00:00"))
                            age_minutes = (datetime.now(timezone.utc) - measured_at).total_seconds() / 60
                            stale = age_minutes > 1440
                        except (TypeError, ValueError):
                            stale = True
                    if not stale:
                        cpcb_station = station
                        cpcb_averages = station_averages
                        cpcb_availability = station_availability
                        cpcb_last_updated = station_last_updated
                    else:
                        stale_cpcb_station = {
                            "name": station["name"],
                            "provider": station["provider"],
                            "last_updated": station_last_updated,
                        }
                stations.append(station)
                if len(stations) >= 8:
                    break

            cpcb_result = CPCBAQICalculator.calculate_cpcb_aqi(
                pollutants=cpcb_averages,
                data_availability=cpcb_availability,
                source_type="cpcb_station",
            )
            if cpcb_station is None:
                if stale_cpcb_station:
                    cpcb_result = {
                        "available": False,
                        "aqi": None,
                        "category": None,
                        "color": None,
                        "health_implication": None,
                        "prominent_pollutant": None,
                        "sub_indices": {},
                        "pollutants_used": [],
                        "pollutants_insufficient": [],
                        "pollutants_missing": [],
                        "data_sufficiency": "stale_station_data",
                        "calculation_standard": "Indian CPCB National AQI",
                        "source_type": "ground_monitoring_station",
                        "station": stale_cpcb_station,
                        "warnings": [
                            "The nearest CPCB station had sufficient pollutant coverage, but its latest hourly record is older than 24 hours."
                        ],
                    }
                else:
                    cpcb_result = {
                        "available": False,
                        "aqi": None,
                        "category": None,
                        "color": None,
                        "health_implication": None,
                        "prominent_pollutant": None,
                        "sub_indices": {},
                        "pollutants_used": [],
                        "pollutants_insufficient": [],
                        "pollutants_missing": [],
                        "data_sufficiency": "station_data_unavailable",
                        "calculation_standard": "Indian CPCB National AQI",
                        "source_type": "ground_monitoring_station",
                        "warnings": ["No CPCB station with at least 16 valid hourly readings and the required pollutant coverage was available."],
                    }
            else:
                cpcb_result["station"] = {
                    "name": cpcb_station["name"],
                    "latitude": cpcb_station["latitude"],
                    "longitude": cpcb_station["longitude"],
                    "provider": cpcb_station["provider"],
                    "owner": cpcb_station.get("owner"),
                    "last_updated": cpcb_last_updated,
                    "source_attribution": "CPCB ground monitoring station via OpenAQ v3",
                }
            return {
                "available": len(stations) > 0,
                "data_type": "ground_monitoring_station",
                "source_attribution": "OpenAQ v3 Monitoring Network (Physical Ground Stations)",
                "stations": stations,
                "cpcb_aqi": cpcb_result,
                "message": (
                    f"Found {len(stations)} monitoring station(s) within {params['radius'] // 1000} km."
                    if stations
                    else f"No active OpenAQ monitoring stations found within {params['radius'] // 1000} km of these coordinates."
                ),
            }, 200
        except requests.Timeout:
            return {
                "available": False,
                "data_type": "ground_monitoring_station",
                "stations": [],
                "message": "OpenAQ monitoring station request timed out.",
            }, 200
        except requests.RequestException as exc:
            logger.error("OpenAQ API error: %s", exc)
            return {
                "available": False,
                "data_type": "ground_monitoring_station",
                "stations": [],
                "message": "Unable to retrieve OpenAQ ground station data right now.",
            }, 200

    @staticmethod
    def get_combined_overview(lat, lon) -> Tuple[dict, int]:
        ok, coords, error = validate_coordinates(lat, lon)
        if not ok:
            return {
                "location": None,
                "air_quality": {"available": False, "error": error},
                "weather": {"available": False, "error": error},
                "monitoring_stations": {"available": False, "stations": [], "message": error},
            }, 400
        lat, lon = coords
        aq_data, aq_status = EnvironmentalService.fetch_air_quality(lat, lon)
        wx_data, wx_status = EnvironmentalService.fetch_weather(lat, lon)
        station_data = aq_data.get("monitoring_stations") or {
            "available": False,
            "data_type": "ground_monitoring_station",
            "stations": [],
            "message": "Station data is unavailable for this request.",
        }

        overall_status = 200 if (aq_status == 200 or wx_status == 200) else aq_status
        return {
            "location": {"latitude": lat, "longitude": lon},
            "air_quality": aq_data,
            "weather": wx_data,
            "monitoring_stations": station_data,
        }, overall_status

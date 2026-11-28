from typing import Optional


def classify_us_aqi(aqi_value: Optional[float]) -> dict:
    """Classify numeric value using the US EPA Air Quality Index (US AQI) scale."""
    if aqi_value is None:
        return {
            "standard": "US AQI (EPA)",
            "level": "Unavailable",
            "color": "slate",
            "guidance": "US AQI reading is currently unavailable for this location.",
        }

    val = float(aqi_value)
    if val <= 50:
        return {
            "standard": "US AQI (EPA)",
            "level": "Good",
            "color": "emerald",
            "guidance": "Air quality is satisfactory with little or no expected risk.",
        }
    if val <= 100:
        return {
            "standard": "US AQI (EPA)",
            "level": "Moderate",
            "color": "amber",
            "guidance": "Acceptable air quality; unusually sensitive individuals should monitor symptoms.",
        }
    if val <= 150:
        return {
            "standard": "US AQI (EPA)",
            "level": "Unhealthy for Sensitive Groups",
            "color": "orange",
            "guidance": "Children, older adults, and sensitive groups should limit prolonged outdoor exertion.",
        }
    if val <= 200:
        return {
            "standard": "US AQI (EPA)",
            "level": "Unhealthy",
            "color": "red",
            "guidance": "Everyone may begin to experience effects; reduce prolonged or heavy outdoor activity.",
        }
    if val <= 300:
        return {
            "standard": "US AQI (EPA)",
            "level": "Very Unhealthy",
            "color": "purple",
            "guidance": "Health alert: avoid prolonged outdoor exertion and keep indoor air filtered.",
        }
    return {
        "standard": "US AQI (EPA)",
        "level": "Hazardous",
        "color": "rose",
        "guidance": "Health warning of emergency conditions. Stay indoors with clean air and follow official advisories.",
    }


def classify_european_aqi(eaqi_value: Optional[float]) -> dict:
    """Classify numeric value using the European Air Quality Index (EAQI) 0-100+ scale."""
    if eaqi_value is None:
        return {
            "standard": "European AQI (EAQI)",
            "level": "Unavailable",
            "color": "slate",
            "guidance": "European AQI reading is currently unavailable.",
        }

    val = float(eaqi_value)
    if val <= 20:
        return {"standard": "European AQI (EAQI)", "level": "Good", "color": "emerald", "guidance": "Good air quality."}
    if val <= 40:
        return {"standard": "European AQI (EAQI)", "level": "Fair", "color": "teal", "guidance": "Fair air quality."}
    if val <= 60:
        return {"standard": "European AQI (EAQI)", "level": "Moderate", "color": "amber", "guidance": "Moderate pollution; sensitive groups take care outdoors."}
    if val <= 80:
        return {"standard": "European AQI (EAQI)", "level": "Poor", "color": "orange", "guidance": "Poor air quality; reduce intense outdoor activity."}
    if val <= 100:
        return {"standard": "European AQI (EAQI)", "level": "Very Poor", "color": "red", "guidance": "Very poor air quality; limit outdoor exposure."}
    return {"standard": "European AQI (EAQI)", "level": "Extremely Poor", "color": "rose", "guidance": "Extremely poor air quality; stay indoors and follow local public health advisories."}


WMO_WEATHER_CODES = {
    0: "Clear sky",
    1: "Mainly clear",
    2: "Partly cloudy",
    3: "Overcast",
    45: "Fog",
    48: "Depositing rime fog",
    51: "Light drizzle",
    53: "Moderate drizzle",
    55: "Dense drizzle",
    61: "Slight rain",
    63: "Moderate rain",
    65: "Heavy rain",
    71: "Slight snow fall",
    73: "Moderate snow fall",
    75: "Heavy snow fall",
    80: "Slight rain showers",
    81: "Moderate rain showers",
    82: "Violent rain showers",
    95: "Thunderstorm",
    96: "Thunderstorm with slight hail",
    99: "Thunderstorm with heavy hail",
}


def describe_wmo_weather_code(code: Optional[int]) -> str:
    if code is None:
        return "Condition unavailable"
    return WMO_WEATHER_CODES.get(int(code), f"Weather code {code}")

#!/usr/bin/env python3
"""Quick API testing script for BreatheWise backend"""
import requests
import json
from datetime import datetime

BASE_URL = "http://localhost:5000/api"

def print_section(title):
    print(f"\n{'='*60}")
    print(f"  {title}")
    print('='*60)

def test_health():
    print_section("1. DATABASE HEALTH CHECK")
    try:
        response = requests.get(f"{BASE_URL}/health", timeout=10)
        print(f"Status: {response.status_code}")
        data = response.json()
        print(json.dumps(data, indent=2))
        return response.status_code == 200 and data.get('database') == 'connected'
    except Exception as e:
        print(f"❌ FAIL: {e}")
        return False

def test_air_quality(lat, lon, city_name):
    print_section(f"2. AIR QUALITY DATA - {city_name}")
    print(f"Coordinates: {lat}, {lon}")
    try:
        response = requests.get(
            f"{BASE_URL}/environment/air-quality",
            params={"lat": lat, "lon": lon},
            timeout=15
        )
        print(f"Status: {response.status_code}")
        data = response.json()
        
        if data.get('available'):
            current = data.get('current', {})
            print(f"\n✓ Data Available: {data.get('data_type')}")
            print(f"  Source: {data.get('source_attribution')}")
            print(f"  Last Updated: {data.get('last_updated')}")
            print(f"  Freshness: {data.get('freshness', {}).get('status')}")
            print(f"\n  US AQI: {current.get('us_aqi')} ({current.get('us_aqi_classification')})")
            print(f"  PM2.5: {current.get('pm2_5')} µg/m³")
            print(f"  PM10: {current.get('pm10')} µg/m³")
            print(f"  O3: {current.get('ozone')} µg/m³")
            print(f"  NO2: {current.get('nitrogen_dioxide')} µg/m³")
            print(f"  CO: {current.get('carbon_monoxide')} µg/m³")
            print(f"  SO2: {current.get('sulphur_dioxide')} µg/m³")
            
            forecast = data.get('forecast_24h', [])
            print(f"\n  24h Forecast: {len(forecast)} hourly readings")
            return True
        else:
            print(f"❌ Data unavailable: {data.get('error')}")
            return False
    except Exception as e:
        print(f"❌ FAIL: {e}")
        return False

def test_weather(lat, lon, city_name):
    print_section(f"3. WEATHER DATA - {city_name}")
    print(f"Coordinates: {lat}, {lon}")
    try:
        response = requests.get(
            f"{BASE_URL}/environment/weather",
            params={"lat": lat, "lon": lon},
            timeout=15
        )
        print(f"Status: {response.status_code}")
        data = response.json()
        
        if data.get('available'):
            current = data.get('current', {})
            print(f"\n✓ Data Available: {data.get('data_type')}")
            print(f"  Source: {data.get('source_attribution')}")
            print(f"  Last Updated: {data.get('last_updated')}")
            print(f"  Freshness: {data.get('freshness', {}).get('status')}")
            print(f"\n  Temperature: {current.get('temperature_c')}°C")
            print(f"  Feels Like: {current.get('apparent_temperature_c')}°C")
            print(f"  Humidity: {current.get('humidity_percent')}%")
            print(f"  Wind Speed: {current.get('wind_speed_kmh')} km/h")
            print(f"  Description: {current.get('weather_description')}")
            return True
        else:
            print(f"❌ Data unavailable: {data.get('error')}")
            return False
    except Exception as e:
        print(f"❌ FAIL: {e}")
        return False

def test_openaq_stations(lat, lon, city_name):
    print_section(f"4. OPENAQ STATION OBSERVATIONS - {city_name}")
    print(f"Coordinates: {lat}, {lon}")
    try:
        response = requests.get(
            f"{BASE_URL}/environment/stations",
            params={"lat": lat, "lon": lon, "radius": 25000},
            timeout=15
        )
        print(f"Status: {response.status_code}")
        data = response.json()
        
        print(f"\n  Data Type: {data.get('data_type')}")
        print(f"  Source: {data.get('source_attribution')}")
        print(f"  Message: {data.get('message')}")
        
        stations = data.get('stations', [])
        print(f"\n  Stations Found: {len(stations)}")
        
        for i, station in enumerate(stations[:3], 1):
            print(f"\n  Station {i}: {station.get('name')}")
            print(f"    Location: {station.get('locality')}, {station.get('country')}")
            print(f"    Distance: {station.get('distance_m')}m")
            print(f"    Observation Status: {station.get('observation_status')}")
            
            measurements = station.get('latest_measurements', [])
            if measurements:
                print(f"    Measurements: {len(measurements)}")
                for m in measurements[:3]:
                    print(f"      - {m.get('parameter')}: {m.get('value')} {m.get('unit')} (freshness: {m.get('freshness')})")
        
        return data.get('available', False) or len(stations) > 0
    except Exception as e:
        print(f"❌ FAIL: {e}")
        return False

def test_location_search(query):
    print_section(f"5. LOCATION SEARCH - '{query}'")
    try:
        response = requests.get(
            f"{BASE_URL}/locations/search",
            params={"q": query, "count": 5},
            timeout=10
        )
        print(f"Status: {response.status_code}")
        data = response.json()
        
        results = data.get('results', [])
        print(f"\n  Results Found: {len(results)}")
        
        for i, result in enumerate(results, 1):
            print(f"\n  {i}. {result.get('display_name', result.get('name'))}")
            print(f"     Coordinates: {result.get('latitude')}, {result.get('longitude')}")
            print(f"     Timezone: {result.get('timezone')}")
        
        return len(results) > 0
    except Exception as e:
        print(f"❌ FAIL: {e}")
        return False

def test_overview(lat, lon, city_name):
    print_section(f"6. COMBINED OVERVIEW - {city_name}")
    print(f"Coordinates: {lat}, {lon}")
    try:
        response = requests.get(
            f"{BASE_URL}/environment/overview",
            params={"lat": lat, "lon": lon},
            timeout=20
        )
        print(f"Status: {response.status_code}")
        data = response.json()
        
        aq = data.get('air_quality', {})
        wx = data.get('weather', {})
        stations = data.get('monitoring_stations', {})
        
        print(f"\n  Air Quality Available: {aq.get('available')}")
        if aq.get('current'):
            print(f"    US AQI: {aq['current'].get('us_aqi')}")
        
        print(f"  Weather Available: {wx.get('available')}")
        if wx.get('current'):
            print(f"    Temperature: {wx['current'].get('temperature_c')}°C")
        
        print(f"  Stations Available: {stations.get('available')}")
        print(f"    Stations Found: {len(stations.get('stations', []))}")
        
        return response.status_code == 200
    except Exception as e:
        print(f"❌ FAIL: {e}")
        return False

if __name__ == "__main__":
    print("\n" + "="*60)
    print("  BREATHEWISE BACKEND API TEST SUITE")
    print("  Testing Real-World Data Integration")
    print("="*60)
    print(f"  Timestamp: {datetime.now().isoformat()}")
    
    results = {}
    
    # Test 1: Database Health
    results['database'] = test_health()
    
    # Test cities
    cities = [
        (10.7905, 78.7047, "Trichy"),
        (13.0827, 80.2707, "Chennai"),
        (11.0168, 76.9558, "Coimbatore"),
        (11.6643, 78.1460, "Salem"),
    ]
    
    for lat, lon, city in cities:
        # Test 2: Air Quality
        results[f'air_quality_{city}'] = test_air_quality(lat, lon, city)
        
        # Test 3: Weather
        results[f'weather_{city}'] = test_weather(lat, lon, city)
        
        # Test 4: OpenAQ Stations
        results[f'stations_{city}'] = test_openaq_stations(lat, lon, city)
        
        # Test 5: Combined Overview
        results[f'overview_{city}'] = test_overview(lat, lon, city)
    
    # Test 6: Location Search
    for city in ["Trichy", "Chennai", "Coimbatore", "Salem"]:
        results[f'search_{city}'] = test_location_search(city)
    
    # Summary
    print_section("TEST SUMMARY")
    passed = sum(1 for v in results.values() if v)
    total = len(results)
    
    print(f"\n  Total Tests: {total}")
    print(f"  Passed: {passed}")
    print(f"  Failed: {total - passed}")
    print(f"  Success Rate: {passed/total*100:.1f}%\n")
    
    for test_name, result in results.items():
        status = "✓ PASS" if result else "✗ FAIL"
        print(f"  {status}: {test_name}")
    
    print("\n" + "="*60 + "\n")

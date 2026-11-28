#!/usr/bin/env python3
"""Comprehensive BreatheWise API Testing Suite"""
import requests
import json
from datetime import datetime

BASE_URL = "http://localhost:5000/api"
test_token = None
test_user_id = None

def print_header(title):
    print(f"\n{'='*70}")
    print(f"  {title}")
    print('='*70)

def print_result(test_name, passed, details=""):
    status = "✓ PASS" if passed else "✗ FAIL"
    print(f"{status} - {test_name}")
    if details:
        print(f"      {details}")

results = []

# TEST 1: Database Health
print_header("TEST 1: DATABASE CONNECTION")
try:
    r = requests.get(f"{BASE_URL}/health", timeout=10)
    data = r.json()
    passed = r.status_code == 200 and data.get('database') == 'connected'
    print_result("Database health check", passed, f"Status: {data.get('database')}")
    results.append(('Database', passed))
except Exception as e:
    print_result("Database health check", False, str(e))
    results.append(('Database', False))

# TEST 2-5: Air Quality for Multiple Cities
cities = [
    (10.7905, 78.7047, "Trichy"),
    (13.0827, 80.2707, "Chennai"),
    (11.0168, 76.9558, "Coimbatore"),
    (11.6643, 78.1460, "Salem"),
]

for lat, lon, city in cities:
    print_header(f"TEST: AIR QUALITY - {city}")
    try:
        r = requests.get(f"{BASE_URL}/environment/air-quality",
                        params={'lat': lat, 'lon': lon}, timeout=15)
        data = r.json()
        passed = r.status_code == 200 and data.get('available')
        
        if passed:
            current = data.get('current', {})
            print(f"  Data Type: {data.get('data_type')}")
            print(f"  Source: {data.get('source_attribution')[:60]}...")
            print(f"  Last Updated: {data.get('last_updated')}")
            print(f"  Freshness: {data.get('freshness', {}).get('status')}")
            print(f"  US AQI: {current.get('us_aqi')} ({current.get('us_aqi_classification')})")
            print(f"  PM2.5: {current.get('pm2_5')} µg/m³")
            print(f"  PM10: {current.get('pm10')} µg/m³")
            print(f"  O₃: {current.get('ozone')} µg/m³")
            print(f"  NO₂: {current.get('nitrogen_dioxide')} µg/m³")
            print(f"  Forecast Hours: {len(data.get('forecast_24h', []))}")
        
        print_result(f"Air quality data for {city}", passed, 
                    f"AQI: {data.get('current', {}).get('us_aqi')}" if passed else data.get('error'))
        results.append((f'AQ-{city}', passed))
    except Exception as e:
        print_result(f"Air quality data for {city}", False, str(e))
        results.append((f'AQ-{city}', False))

# TEST 6-9: Weather for Multiple Cities
for lat, lon, city in cities:
    print_header(f"TEST: WEATHER - {city}")
    try:
        r = requests.get(f"{BASE_URL}/environment/weather",
                        params={'lat': lat, 'lon': lon}, timeout=15)
        data = r.json()
        passed = r.status_code == 200 and data.get('available')
        
        if passed:
            current = data.get('current', {})
            print(f"  Source: {data.get('source_attribution')}")
            print(f"  Last Updated: {data.get('last_updated')}")
            print(f"  Freshness: {data.get('freshness', {}).get('status')}")
            print(f"  Temperature: {current.get('temperature_c')}°C")
            print(f"  Feels Like: {current.get('apparent_temperature_c')}°C")
            print(f"  Humidity: {current.get('humidity_percent')}%")
            print(f"  Wind Speed: {current.get('wind_speed_kmh')} km/h")
            print(f"  Conditions: {current.get('weather_description')}")
        
        print_result(f"Weather data for {city}", passed,
                    f"Temp: {data.get('current', {}).get('temperature_c')}°C" if passed else data.get('error'))
        results.append((f'Weather-{city}', passed))
    except Exception as e:
        print_result(f"Weather data for {city}", False, str(e))
        results.append((f'Weather-{city}', False))

# TEST 10: OpenAQ Stations
print_header("TEST: OPENAQ GROUND STATIONS - Trichy")
try:
    r = requests.get(f"{BASE_URL}/environment/stations",
                    params={'lat': 10.7905, 'lon': 78.7047, 'radius': 25000}, timeout=15)
    data = r.json()
    stations = data.get('stations', [])
    
    print(f"  Source: {data.get('source_attribution')}")
    print(f"  Message: {data.get('message')}")
    print(f"  Stations Found: {len(stations)}")
    
    for i, station in enumerate(stations[:2], 1):
        print(f"\n  Station {i}: {station.get('name')}")
        print(f"    Distance: {station.get('distance_m')}m")
        print(f"    Observation Status: {station.get('observation_status')}")
        measurements = station.get('latest_measurements', [])
        if measurements:
            print(f"    Measurements: {len(measurements)}")
            for m in measurements[:2]:
                print(f"      - {m.get('parameter')}: {m.get('value')} {m.get('unit')}")
    
    # Pass if we got a valid response (stations may or may not be available)
    passed = r.status_code == 200
    print_result("OpenAQ station data", passed, f"{len(stations)} stations")
    results.append(('OpenAQ', passed))
except Exception as e:
    print_result("OpenAQ station data", False, str(e))
    results.append(('OpenAQ', False))

# TEST 11-14: Location Search
for city_name in ["Trichy", "Chennai", "Coimbatore", "Salem"]:
    print_header(f"TEST: LOCATION SEARCH - {city_name}")
    try:
        r = requests.get(f"{BASE_URL}/locations/search",
                        params={'q': city_name, 'count': 5}, timeout=10)
        data = r.json()
        results_list = data.get('results', [])
        
        print(f"  Results Found: {len(results_list)}")
        for i, result in enumerate(results_list[:3], 1):
            print(f"  {i}. {result.get('display_name', result.get('name'))}")
            print(f"     Lat: {result.get('latitude')}, Lon: {result.get('longitude')}")
        
        passed = r.status_code == 200 and len(results_list) > 0
        print_result(f"Location search for {city_name}", passed, 
                    f"{len(results_list)} results")
        results.append((f'Search-{city_name}', passed))
    except Exception as e:
        print_result(f"Location search for {city_name}", False, str(e))
        results.append((f'Search-{city_name}', False))

# TEST 15: User Registration
print_header("TEST: USER REGISTRATION")
try:
    test_email = f"test_{datetime.now().timestamp()}@breathewise.test"
    r = requests.post(f"{BASE_URL}/auth/register", json={
        'name': 'Test User',
        'email': test_email,
        'password': 'TestPassword123!',
        'city': 'Trichy',
        'latitude': 10.7905,
        'longitude': 78.7047
    }, timeout=10)
    data = r.json()
    
    if r.status_code == 200 or r.status_code == 201:
        test_token = data.get('access_token')
        test_user_id = data.get('user', {}).get('id')
        passed = test_token is not None
        print(f"  User ID: {test_user_id}")
        print(f"  Email: {test_email}")
        print(f"  Token received: {'Yes' if test_token else 'No'}")
    else:
        passed = False
        print(f"  Error: {data.get('error')}")
    
    print_result("User registration", passed)
    results.append(('Registration', passed))
except Exception as e:
    print_result("User registration", False, str(e))
    results.append(('Registration', False))
    test_token = None

# TEST 16: User Login
print_header("TEST: USER LOGIN")
if test_token:
    try:
        r = requests.post(f"{BASE_URL}/auth/login", json={
            'email': test_email,
            'password': 'TestPassword123!'
        }, timeout=10)
        data = r.json()
        passed = r.status_code == 200 and 'access_token' in data
        
        print(f"  Login successful: {passed}")
        print(f"  Token received: {'Yes' if data.get('access_token') else 'No'}")
        
        print_result("User login", passed)
        results.append(('Login', passed))
    except Exception as e:
        print_result("User login", False, str(e))
        results.append(('Login', False))
else:
    print("  Skipped - registration failed")
    results.append(('Login', False))

# TEST 17: Profile Access (Protected Route)
print_header("TEST: AUTHENTICATED PROFILE ACCESS")
if test_token:
    try:
        headers = {'Authorization': f'Bearer {test_token}'}
        r = requests.get(f"{BASE_URL}/profile", headers=headers, timeout=10)
        data = r.json()
        passed = r.status_code == 200
        
        print(f"  Name: {data.get('name')}")
        print(f"  Email: {data.get('email')}")
        print(f"  City: {data.get('city')}")
        print(f"  Coordinates: {data.get('latitude')}, {data.get('longitude')}")
        
        print_result("Profile access", passed)
        results.append(('Profile', passed))
    except Exception as e:
        print_result("Profile access", False, str(e))
        results.append(('Profile', False))
else:
    print("  Skipped - no authentication token")
    results.append(('Profile', False))

# TEST 18: Daily Routine Generation
print_header("TEST: AI DAILY ROUTINE GENERATION")
if test_token:
    try:
        headers = {'Authorization': f'Bearer {test_token}'}
        r = requests.post(f"{BASE_URL}/ai/daily-routine", 
                         headers=headers,
                         json={
                             'lat': 10.7905,
                             'lon': 78.7047,
                             'location_name': 'Trichy'
                         }, timeout=20)
        data = r.json()
        passed = r.status_code == 200 and 'plan' in data
        
        if passed:
            print(f"  Status: {data.get('status_message')}")
            plan = data.get('plan', {})
            for period in ['morning', 'afternoon', 'evening', 'night']:
                activities = plan.get(period, [])
                print(f"  {period.capitalize()}: {len(activities)} activities")
        
        print_result("Daily routine generation", passed)
        results.append(('DailyRoutine', passed))
    except Exception as e:
        print_result("Daily routine generation", False, str(e))
        results.append(('DailyRoutine', False))
else:
    print("  Skipped - no authentication token")
    results.append(('DailyRoutine', False))

# TEST 19: Indoor Air Advisor
print_header("TEST: AI INDOOR AIR ADVISOR")
if test_token:
    try:
        headers = {'Authorization': f'Bearer {test_token}'}
        r = requests.post(f"{BASE_URL}/ai/indoor-advisor",
                         headers=headers,
                         json={
                             'lat': 10.7905,
                             'lon': 78.7047,
                             'location_name': 'Trichy',
                             'purifier_available': True,
                             'ventilation_type': 'natural_windows'
                         }, timeout=20)
        data = r.json()
        passed = r.status_code == 200 and 'recommendations' in data
        
        if passed:
            print(f"  Status: {data.get('status_message')}")
            recs = data.get('recommendations', [])
            print(f"  Recommendations: {len(recs)}")
            for i, rec in enumerate(recs[:3], 1):
                print(f"    {i}. {rec.get('category', 'General')}: {rec.get('action', '')[:50]}...")
        
        print_result("Indoor air advisor", passed)
        results.append(('IndoorAdvisor', passed))
    except Exception as e:
        print_result("Indoor air advisor", False, str(e))
        results.append(('IndoorAdvisor', False))
else:
    print("  Skipped - no authentication token")
    results.append(('IndoorAdvisor', False))

# TEST 20: Sustainable Travel Comparison
print_header("TEST: SUSTAINABLE TRAVEL COMPARISON")
if test_token:
    try:
        headers = {'Authorization': f'Bearer {test_token}'}
        r = requests.post(f"{BASE_URL}/sustainability/compare",
                         headers=headers,
                         json={
                             'distance_km': 10,
                             'baseline_mode': 'car_alone',
                             'lat': 10.7905,
                             'lon': 78.7047,
                             'location_name': 'Trichy'
                         }, timeout=15)
        data = r.json()
        passed = r.status_code == 200 and 'comparison' in data
        
        if passed:
            comparison = data.get('comparison', {})
            print(f"  Distance: {comparison.get('distance_km')} km")
            print(f"  Baseline: {comparison.get('baseline_mode')}")
            alternatives = comparison.get('alternatives', [])
            print(f"  Alternatives: {len(alternatives)}")
            for alt in alternatives[:3]:
                print(f"    - {alt.get('mode')}: {alt.get('co2_kg')} kg CO2 (saves {alt.get('savings_kg')} kg)")
        
        print_result("Travel comparison", passed)
        results.append(('TravelCompare', passed))
    except Exception as e:
        print_result("Travel comparison", False, str(e))
        results.append(('TravelCompare', False))
else:
    print("  Skipped - no authentication token")
    results.append(('TravelCompare', False))

# TEST 21: Activity Logging
print_header("TEST: ACTIVITY LOGGING")
if test_token:
    try:
        headers = {'Authorization': f'Bearer {test_token}'}
        r = requests.post(f"{BASE_URL}/activities",
                         headers=headers,
                         json={
                             'category': 'public_transport',
                             'title': 'Took bus to work',
                             'transport_mode': 'bus',
                             'replaced_mode': 'car_alone',
                             'distance_km': 15,
                             'activity_date': datetime.now().strftime('%Y-%m-%d')
                         }, timeout=10)
        data = r.json()
        passed = r.status_code in [200, 201]
        
        if passed:
            print(f"  Activity ID: {data.get('id')}")
            print(f"  Title: {data.get('title')}")
            print(f"  CO2 Saved: {data.get('estimated_co2_saved_kg')} kg")
        
        print_result("Activity logging", passed)
        results.append(('ActivityLog', passed))
    except Exception as e:
        print_result("Activity logging", False, str(e))
        results.append(('ActivityLog', False))
else:
    print("  Skipped - no authentication token")
    results.append(('ActivityLog', False))

# TEST 22: Impact Tracker
print_header("TEST: IMPACT TRACKER")
if test_token:
    try:
        headers = {'Authorization': f'Bearer {test_token}'}
        r = requests.get(f"{BASE_URL}/impact", headers=headers, timeout=10)
        data = r.json()
        passed = r.status_code == 200
        
        if passed:
            summary = data.get('summary', {})
            print(f"  Total CO2 Saved: {summary.get('total_co2_saved_kg', 0)} kg")
            print(f"  Activities Completed: {summary.get('total_activities', 0)}")
            print(f"  Public Transport Trips: {summary.get('public_transport_trips', 0)}")
            trend = data.get('trend', [])
            print(f"  Trend Data Points: {len(trend)}")
        
        print_result("Impact tracker", passed)
        results.append(('ImpactTracker', passed))
    except Exception as e:
        print_result("Impact tracker", False, str(e))
        results.append(('ImpactTracker', False))
else:
    print("  Skipped - no authentication token")
    results.append(('ImpactTracker', False))

# SUMMARY
print_header("TEST SUMMARY")
passed_count = sum(1 for _, passed in results if passed)
total_count = len(results)
percentage = (passed_count / total_count * 100) if total_count > 0 else 0

print(f"\n  Total Tests: {total_count}")
print(f"  Passed: {passed_count}")
print(f"  Failed: {total_count - passed_count}")
print(f"  Success Rate: {percentage:.1f}%\n")

print("  Detailed Results:")
for name, passed in results:
    status = "✓" if passed else "✗"
    print(f"    {status} {name}")

print("\n" + "="*70)
print(f"  Test completed at: {datetime.now().isoformat()}")
print("="*70 + "\n")

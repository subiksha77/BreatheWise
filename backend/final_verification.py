#!/usr/bin/env python3
"""
FINAL INDEPENDENT VERIFICATION TEST SUITE
Honest assessment of BreatheWise functionality
"""
import requests
import json
import time
from datetime import datetime

BASE_URL = "http://localhost:5000/api"
results = []

def log_result(test_name, passed, details="", evidence=""):
    status = "PASS" if passed else "FAIL"
    results.append({
        "test": test_name,
        "status": status,
        "details": details,
        "evidence": evidence
    })
    print(f"\n{'='*70}")
    print(f"{status}: {test_name}")
    if details:
        print(f"Details: {details}")
    if evidence:
        print(f"Evidence: {evidence[:200]}...")
    print('='*70)

print("\n" + "="*70)
print("BREATHEWISE FINAL INDEPENDENT VERIFICATION")
print("="*70)
print(f"Test Start Time: {datetime.now().isoformat()}")
print(f"Backend URL: {BASE_URL}")

# TEST 1: Database Health
print("\n[TEST 1] Database Connection")
try:
    r = requests.get(f"{BASE_URL}/health", timeout=10)
    data = r.json()
    passed = r.status_code == 200 and data.get('database') == 'connected'
    log_result("Database Health Check", passed, 
               f"Status: {r.status_code}, DB: {data.get('database')}",
               json.dumps(data))
except Exception as e:
    log_result("Database Health Check", False, str(e))

# TEST 2-5: Real Air Quality Data for Test Cities
cities = [
    (10.7905, 78.7047, "Trichy"),
    (13.0827, 80.2707, "Chennai"),
    (11.0168, 76.9558, "Coimbatore"),
    (11.6643, 78.1460, "Salem"),
]

for lat, lon, city in cities:
    print(f"\n[TEST] Air Quality - {city}")
    try:
        r = requests.get(f"{BASE_URL}/environment/air-quality",
                        params={'lat': lat, 'lon': lon}, timeout=20)
        data = r.json()
        
        if data.get('available'):
            current = data.get('current', {})
            aqi = current.get('us_aqi')
            pm25 = current.get('pm2_5')
            timestamp = data.get('last_updated')
            freshness = data.get('freshness', {}).get('status')
            
            # Check if data is real (not None, not 0, has timestamp)
            has_real_data = aqi is not None and timestamp is not None
            
            evidence = f"AQI:{aqi}, PM2.5:{pm25}, Time:{timestamp}, Fresh:{freshness}"
            
            log_result(f"Real AQ Data - {city}", has_real_data,
                      f"Retrieved actual measurements",
                      evidence)
        else:
            log_result(f"Real AQ Data - {city}", False,
                      f"Data unavailable: {data.get('error')}")
    except Exception as e:
        log_result(f"Real AQ Data - {city}", False, str(e))

# TEST 6-9: Real Weather Data
for lat, lon, city in cities:
    print(f"\n[TEST] Weather - {city}")
    try:
        r = requests.get(f"{BASE_URL}/environment/weather",
                        params={'lat': lat, 'lon': lon}, timeout=20)
        data = r.json()
        
        if data.get('available'):
            current = data.get('current', {})
            temp = current.get('temperature_c')
            timestamp = data.get('last_updated')
            
            has_real_data = temp is not None and timestamp is not None
            evidence = f"Temp:{temp}°C, Time:{timestamp}"
            
            log_result(f"Real Weather - {city}", has_real_data,
                      f"Retrieved actual weather",
                      evidence)
        else:
            log_result(f"Real Weather - {city}", False,
                      f"Weather unavailable: {data.get('error')}")
    except Exception as e:
        log_result(f"Real Weather - {city}", False, str(e))

# TEST 10: OpenAQ Station Data
print(f"\n[TEST] OpenAQ Ground Stations")
try:
    r = requests.get(f"{BASE_URL}/environment/stations",
                    params={'lat': 10.7905, 'lon': 78.7047, 'radius': 25000},
                    timeout=30)
    data = r.json()
    
    stations = data.get('stations', [])
    has_stations = len(stations) > 0
    
    if has_stations:
        station = stations[0]
        measurements = station.get('latest_measurements', [])
        evidence = f"Found {len(stations)} stations, {len(measurements)} measurements"
        if measurements:
            evidence += f", First: {measurements[0].get('parameter')}={measurements[0].get('value')}"
    else:
        evidence = data.get('message', 'No stations found')
    
    log_result("OpenAQ Real Station Data", has_stations,
              f"Stations: {len(stations)}",
              evidence)
except Exception as e:
    log_result("OpenAQ Real Station Data", False, str(e))

# TEST 11: Location Search Accuracy
print(f"\n[TEST] Location Search Accuracy")
for search_city in ["Trichy", "Chennai", "Coimbatore", "Salem"]:
    try:
        r = requests.get(f"{BASE_URL}/locations/search",
                        params={'q': search_city, 'count': 5}, timeout=10)
        data = r.json()
        results_list = data.get('results', [])
        
        # Check if first result matches expected city
        if results_list:
            first = results_list[0]
            name = first.get('name', '').lower()
            matches = search_city.lower() in name
            
            log_result(f"Location Search - {search_city}", matches,
                      f"Top result: {first.get('display_name', 'N/A')}",
                      f"Lat:{first.get('latitude')}, Lon:{first.get('longitude')}")
        else:
            log_result(f"Location Search - {search_city}", False,
                      "No results returned")
    except Exception as e:
        log_result(f"Location Search - {search_city}", False, str(e))

# TEST 12: User Authentication
print(f"\n[TEST] User Authentication")
try:
    test_email = f"verify_{int(time.time())}@test.local"
    r = requests.post(f"{BASE_URL}/auth/register", json={
        'name': 'Verification User',
        'email': test_email,
        'password': 'TestPass123!',
        'city': 'Trichy',
        'latitude': 10.7905,
        'longitude': 78.7047
    }, timeout=10)
    
    if r.status_code in [200, 201]:
        token = r.json().get('access_token')
        log_result("User Registration & JWT", bool(token),
                  f"User created with token",
                  f"Token length: {len(token) if token else 0}")
        
        # Try login
        r = requests.post(f"{BASE_URL}/auth/login", json={
            'email': test_email,
            'password': 'TestPass123!'
        }, timeout=10)
        
        login_token = r.json().get('access_token')
        log_result("User Login", bool(login_token),
                  "Login successful")
    else:
        log_result("User Registration & JWT", False,
                  f"Status: {r.status_code}")
except Exception as e:
    log_result("User Registration & JWT", False, str(e))

# TEST 13: Gemini AI Status (HONEST ASSESSMENT)
print(f"\n[TEST] Gemini AI - Honest Assessment")
try:
    if token:
        headers = {'Authorization': f'Bearer {token}'}
        start_time = time.time()
        
        try:
            r = requests.post(f"{BASE_URL}/ai/daily-routine",
                             headers=headers,
                             json={
                                 'lat': 10.7905,
                                 'lon': 78.7047,
                                 'location_name': 'Trichy'
                             }, timeout=25)
            
            elapsed = time.time() - start_time
            data = r.json()
            
            ai_available = data.get('ai_available', False)
            source = data.get('source', 'unknown')
            
            if ai_available and source != 'deterministic_baseline':
                log_result("Gemini AI Active", True,
                          f"AI responding in {elapsed:.1f}s, Source: {source}")
            else:
                log_result("Gemini AI Active", False,
                          f"Using fallback: {source}",
                          data.get('status_message', ''))
        except requests.Timeout:
            log_result("Gemini AI Active", False,
                      "Request timed out after 25s",
                      "Using deterministic fallback")
    else:
        log_result("Gemini AI Active", False, "No auth token available")
except Exception as e:
    log_result("Gemini AI Active", False, str(e))

# TEST 14: No Hardcoded Values Check
print(f"\n[TEST] No Hardcoded Environmental Values")
try:
    # Get data for two different cities and compare
    r1 = requests.get(f"{BASE_URL}/environment/air-quality",
                     params={'lat': 10.7905, 'lon': 78.7047}, timeout=15)
    r2 = requests.get(f"{BASE_URL}/environment/air-quality",
                     params={'lat': 13.0827, 'lon': 80.2707}, timeout=15)
    
    aqi1 = r1.json().get('current', {}).get('us_aqi')
    aqi2 = r2.json().get('current', {}).get('us_aqi')
    
    # Values should be different for different cities
    values_differ = aqi1 != aqi2 if (aqi1 and aqi2) else False
    
    log_result("No Hardcoded AQI Values", values_differ,
              f"Trichy AQI: {aqi1}, Chennai AQI: {aqi2}",
              "Values differ between cities (not hardcoded)")
except Exception as e:
    log_result("No Hardcoded AQI Values", False, str(e))

# TEST 15: MySQL Persistence
print(f"\n[TEST] MySQL Data Persistence")
try:
    if token:
        headers = {'Authorization': f'Bearer {token}'}
        
        # Create a family member
        r = requests.post(f"{BASE_URL}/family",
                         headers=headers,
                         json={
                             'name': 'Test Family Member',
                             'age_group': 'adult',
                             'activity_level': 'moderate',
                             'sensitivity_category': 'none'
                         }, timeout=10)
        
        created = r.status_code in [200, 201]
        
        # Retrieve it back
        r = requests.get(f"{BASE_URL}/family", headers=headers, timeout=10)
        members = r.json()
        retrieved = len(members) > 0
        
        persisted = created and retrieved
        
        log_result("MySQL Persistence", persisted,
                  f"Created and retrieved {len(members)} family members")
    else:
        log_result("MySQL Persistence", False, "No auth token")
except Exception as e:
    log_result("MySQL Persistence", False, str(e))

# TEST 16: Indian CPCB AQI Support Check
print(f"\n[TEST] Indian CPCB AQI Support")
try:
    r = requests.get(f"{BASE_URL}/environment/air-quality",
                    params={'lat': 10.7905, 'lon': 78.7047}, timeout=15)
    data = r.json()
    
    # Check what AQI standards are available
    current = data.get('current', {})
    has_us_aqi = 'us_aqi' in current
    has_indian_aqi = 'indian_aqi' in current or 'cpcb_aqi' in current
    
    log_result("Indian CPCB AQI Calculation", has_indian_aqi,
              f"US AQI: {has_us_aqi}, Indian CPCB AQI: {has_indian_aqi}",
              "Only US EPA AQI available from Open-Meteo")
except Exception as e:
    log_result("Indian CPCB AQI Calculation", False, str(e))

# TEST 17: Security - Password Not Exposed
print(f"\n[TEST] Security - Passwords Not Exposed")
try:
    if token:
        headers = {'Authorization': f'Bearer {token}'}
        r = requests.get(f"{BASE_URL}/profile", headers=headers, timeout=10)
        profile = r.json()
        
        has_password = 'password' in profile or 'password_hash' in profile
        secure = not has_password
        
        log_result("Passwords Not Exposed", secure,
                  f"Profile fields: {list(profile.keys())[:5]}")
    else:
        log_result("Passwords Not Exposed", False, "No auth token")
except Exception as e:
    log_result("Passwords Not Exposed", False, str(e))

# FINAL SUMMARY
print("\n" + "="*70)
print("FINAL VERIFICATION SUMMARY")
print("="*70)

passed = sum(1 for r in results if r['status'] == 'PASS')
failed = sum(1 for r in results if r['status'] == 'FAIL')
total = len(results)

print(f"\nTotal Tests: {total}")
print(f"Passed: {passed}")
print(f"Failed: {failed}")
print(f"Pass Rate: {passed/total*100:.1f}%")

print("\nDETAILED RESULTS:")
for r in results:
    print(f"  {r['status']}: {r['test']}")
    if r['details']:
        print(f"       {r['details']}")

print(f"\nTest End Time: {datetime.now().isoformat()}")
print("="*70)

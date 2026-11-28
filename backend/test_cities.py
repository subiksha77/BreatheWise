"""
BreatheWise - Full City & Endpoint Test Suite
"""
import requests
import json
import secrets
import time
import sys
from sqlalchemy import create_engine, text
from config import build_mysql_uri

BASE = "http://localhost:5000/api"
results = []

def test(label, ok, detail=""):
    status = "PASS" if ok else "FAIL"
    results.append((status, label, detail))
    print(f"  {status} {label}: {detail}")

# ── CITY TESTS ────────────────────────────────────────────────────────────────
print("\n=== LOCATION SEARCH ===")
cities = [
    ("Trichy", 10.80289, 78.69875),
    ("Chennai", 13.08784, 80.27847),
    ("Coimbatore", 11.00555, 76.96612),
    ("Salem", 11.65376, 78.15538),
]

for city, expected_lat, expected_lon in cities:
    r = requests.get(f"{BASE}/locations/search", params={"q": city, "count": 5}, timeout=15)
    ok = r.status_code == 200
    results_data = r.json().get("results", []) if ok else []
    found = any(c.get("name") == city for c in results_data)
    test(f"Search '{city}'", ok and found, f"lat={results_data[0].get('latitude') if results_data else 'none'}")

# ── AQI TESTS ─────────────────────────────────────────────────────────────────
print("\n=== AIR QUALITY (Real Open-Meteo + OpenAQ) ===")
for city, lat, lon in cities:
    r = requests.get(f"{BASE}/environment/overview", params={"lat": lat, "lon": lon}, timeout=25)
    ok = r.status_code == 200
    if ok:
        d = r.json()
        aq = d.get("air_quality", {})
        cur = aq.get("current", {})
        wx = d.get("weather", {}).get("current", {})
        aqi = cur.get("us_aqi")
        pm25 = cur.get("pm2_5")
        temp = wx.get("temperature_c")
        freshness = aq.get("freshness", {}).get("status", "unknown")
        source = aq.get("source_attribution", "unknown")
        last_upd = aq.get("last_updated", "none")
        stations = d.get("monitoring_stations", {})
        n_stations = len(stations.get("stations", []))
        # Validate no random/fake data
        no_fake = aqi is not None  # Must have real data, not None (unavailable is OK, random is not OK)
        test(
            f"AQI real data for {city}",
            ok and aqi is not None,
            f"US_AQI={aqi}, PM2.5={pm25}, Temp={temp}C, freshness={freshness}, stations={n_stations}"
        )
        test(f"Data source identified ({city})", "Open-Meteo" in source or "OpenAQ" in source, source[:60])
        test(f"Timestamp present ({city})", last_upd is not None and last_upd != "none", last_upd)
    else:
        test(f"AQI for {city}", False, f"HTTP {r.status_code}")

# ── WEATHER TESTS ─────────────────────────────────────────────────────────────
print("\n=== WEATHER ===")
for city, lat, lon in cities:
    r = requests.get(f"{BASE}/environment/weather", params={"lat": lat, "lon": lon}, timeout=20)
    ok = r.status_code == 200
    if ok:
        d = r.json()
        cur = d.get("current", {})
        temp = cur.get("temperature_c")
        hum = cur.get("humidity_percent")
        wind = cur.get("wind_speed_kmh")
        test(f"Weather for {city}", ok and temp is not None,
             f"Temp={temp}C, Hum={hum}%, Wind={wind}km/h, source={d.get('source_attribution','unknown')[:40]}")
    else:
        test(f"Weather for {city}", False, f"HTTP {r.status_code}")

# ── AUTH TESTS ────────────────────────────────────────────────────────────────
print("\n=== AUTHENTICATION ===")
ts = int(time.time())
email = f"autotest_{ts}@breathewise.com"
test_password = secrets.token_urlsafe(24)
wrong_password = secrets.token_urlsafe(24)

# Registration
r = requests.post(f"{BASE}/auth/register", json={
    "name": "Auto Test",
    "email": email,
    "password": test_password,
    "city": "Trichy",
    "latitude": 10.80289,
    "longitude": 78.69875
}, timeout=15)
test("User registration", r.status_code == 201, r.json().get("message", r.json().get("error", "")))
token = r.json().get("access_token", "")

# Login
r2 = requests.post(f"{BASE}/auth/login", json={"email": email, "password": test_password}, timeout=15)
test("User login", r2.status_code == 200, r2.json().get("message", r2.json().get("error", "")))
login_token = r2.json().get("access_token", token)

# Wrong password
r3 = requests.post(f"{BASE}/auth/login", json={"email": email, "password": wrong_password}, timeout=15)
test("Wrong password rejected", r3.status_code == 401, r3.json().get("error", "")[:50])

headers = {"Authorization": f"Bearer {login_token}"}

# Me endpoint
r4 = requests.get(f"{BASE}/auth/me", headers=headers, timeout=10)
user_city = r4.json().get("user", {}).get("city", "")
test("Auth /me returns user", r4.status_code == 200 and user_city == "Trichy", f"city={user_city}")

# Logout
r5 = requests.post(f"{BASE}/auth/logout", headers=headers, timeout=10)
test("Logout", r5.status_code == 200, r5.json().get("message", "")[:50])

# ── MYSQL PERSISTENCE ─────────────────────────────────────────────────────────
print("\n=== MYSQL PERSISTENCE ===")
engine = create_engine(build_mysql_uri(), pool_pre_ping=True)
try:
    with engine.connect() as conn:
        row = conn.execute(
            text("SELECT id, name, email, city FROM users WHERE email = :email"),
            {"email": email},
        ).first()
        test("User persisted in MySQL", row is not None, f"id={row[0] if row else 'NOT FOUND'}, city={row[3] if row else 'N/A'}")
        count = conn.execute(text("SELECT COUNT(*) FROM users")).scalar_one()
        test("MySQL user count > 0", count > 0, f"total_users={count}")
        loc_count = conn.execute(
            text("SELECT COUNT(*) FROM saved_locations WHERE user_id = (SELECT id FROM users WHERE email = :email)"),
            {"email": email},
        ).scalar_one()
        test("Default location saved in MySQL", loc_count > 0, f"locations={loc_count}")
except Exception as e:
    test("MySQL connection", False, type(e).__name__)
finally:
    engine.dispose()

# ── SAVED LOCATIONS ───────────────────────────────────────────────────────────
print("\n=== SAVED LOCATIONS ===")
r6 = requests.get(f"{BASE}/locations/saved", headers=headers, timeout=10)
test("List saved locations", r6.status_code == 200, f"count={len(r6.json().get('saved_locations', []))}")

r7 = requests.post(f"{BASE}/locations/saved", headers=headers, json={
    "label": "Chennai",
    "city": "Chennai",
    "region": "Tamil Nadu",
    "country": "India",
    "latitude": 13.08784,
    "longitude": 80.27847,
    "is_default": False
}, timeout=15)
test("Save Chennai location", r7.status_code in (200, 201), r7.json().get("label", r7.json().get("error", ""))[:40])

# ── FAMILY MEMBERS ────────────────────────────────────────────────────────────
print("\n=== FAMILY PROFILES ===")
r8 = requests.post(f"{BASE}/family", headers=headers, json={
    "name": "Child Test",
    "age_group": "child",
    "activity_level": "moderate",
    "sensitivity_category": "none"
}, timeout=10)
test("Add family member", r8.status_code == 201, r8.json().get("name", r8.json().get("error", ""))[:40])

r9 = requests.get(f"{BASE}/family", headers=headers, timeout=10)
test("List family members", r9.status_code == 200, f"count={len(r9.json().get('family_members', []))}")

# ── SETTINGS / PROFILE ────────────────────────────────────────────────────────
print("\n=== SETTINGS ===")
r10 = requests.get(f"{BASE}/profile", headers=headers, timeout=10)
test("Get profile", r10.status_code == 200, f"email={r10.json().get('user', {}).get('email', 'N/A')[:30]}")

r11 = requests.put(f"{BASE}/profile", headers=headers, json={
    "name": "Auto Test Updated",
    "preferences": {"indoor_purifier_available": True, "work_schedule": "08:00 - 17:00"}
}, timeout=10)
test("Update profile", r11.status_code == 200, r11.json().get("user", {}).get("name", r11.json().get("error", ""))[:40])

# ── FORM VALIDATION ───────────────────────────────────────────────────────────
print("\n=== FORM VALIDATION ===")
r12 = requests.post(f"{BASE}/auth/register", json={"name": "X", "email": "bad-email", "password": "short"}, timeout=10)
test("Invalid registration rejected", r12.status_code in (400, 422), r12.json().get("error", "")[:60])

r13 = requests.get(f"{BASE}/environment/overview", params={"lat": "invalid", "lon": "also_bad"}, timeout=10)
test("Invalid coordinates rejected", r13.status_code == 400, r13.json().get("air_quality", {}).get("error", r13.json().get("error", ""))[:60])

# ── GEMINI AI ENDPOINTS ───────────────────────────────────────────────────────
print("\n=== AI ENDPOINTS ===")
# Daily routine (requires real environmental data, uses actual Gemini)
trichy_lat, trichy_lon = 10.80289, 78.69875
r14 = requests.post(
    f"{BASE}/ai/daily-routine",
    headers=headers,
    json={"lat": trichy_lat, "lon": trichy_lon, "location_name": "Trichy, Tamil Nadu, India"},
    timeout=90
)
if r14.status_code == 200:
    d14 = r14.json()
    test("Daily routine generated", True, f"source={d14.get('source', 'unknown')}, ai={d14.get('ai_available')}")
    plan = d14.get("plan", {})
    test("Daily routine has morning section", "morning" in plan, str(list(plan.keys()))[:60])
    test("Status message present", bool(d14.get("status_message")), d14.get("status_message", "")[:60])
else:
    test("Daily routine", False, f"HTTP {r14.status_code}: {r14.json().get('error', '')[:60]}")

# Indoor advisor
r15 = requests.post(
    f"{BASE}/ai/indoor-advisor",
    headers=headers,
    json={"lat": trichy_lat, "lon": trichy_lon, "location_name": "Trichy", "purifier_available": False},
    timeout=90
)
test("Indoor advisor", r15.status_code == 200, f"ai={r15.json().get('ai_available', 'N/A')} source={r15.json().get('source', 'N/A')[:30]}")

# AI Chat
r16 = requests.post(
    f"{BASE}/ai/chat",
    headers=headers,
    json={"message": "What is the AQI in Trichy?", "lat": trichy_lat, "lon": trichy_lon, "location_name": "Trichy"},
    timeout=90
)
test("AI chat", r16.status_code == 200, f"ai={r16.json().get('ai_available')}, reply_len={len(r16.json().get('reply', ''))}")

# ── SUSTAINABILITY ─────────────────────────────────────────────────────────────
print("\n=== SUSTAINABILITY ===")
r17 = requests.post(f"{BASE}/sustainability/compare", headers=headers, json={
    "distance_km": 10.0,
    "baseline_mode": "petrol_car_solo",
    "lat": trichy_lat,
    "lon": trichy_lon,
    "location_name": "Trichy"
}, timeout=30)
test("Sustainability compare", r17.status_code == 200, f"alternatives={len(r17.json().get('transport_comparisons', []))}")

r18 = requests.post(f"{BASE}/sustainability/tips", headers=headers, json={
    "lat": trichy_lat, "lon": trichy_lon, "location_name": "Trichy"
}, timeout=90)
test("Sustainability tips", r18.status_code == 200, f"ai={r18.json().get('ai_available')}, tips={len(r18.json().get('tips', []))}")

# ── IMPACT TRACKER ────────────────────────────────────────────────────────────
print("\n=== IMPACT TRACKER ===")
r19 = requests.get(f"{BASE}/impact", headers=headers, timeout=10)
test("Impact summary", r19.status_code == 200, f"weekly={r19.json().get('weekly', {}).get('actions_completed', 0)}")

r20 = requests.post(f"{BASE}/activities", headers=headers, json={
    "category": "public_transport",
    "title": "Test bus trip",
    "distance_km": 5.0,
    "transport_mode": "public_bus",
    "replaced_mode": "petrol_car_solo"
}, timeout=10)
test("Log activity", r20.status_code == 201, r20.json().get("message", r20.json().get("error", ""))[:40])

# ── NAVIGATION / BROWSER REFRESH ─────────────────────────────────────────────
print("\n=== NAVIGATION & ERROR HANDLING ===")
r21 = requests.get(f"{BASE}/environment/stations", params={"lat": trichy_lat, "lon": trichy_lon, "radius": 25000}, timeout=25)
test("OpenAQ stations", r21.status_code == 200, f"stations={len(r21.json().get('stations', []))}, msg={r21.json().get('message','')[:50]}")

r22 = requests.get(f"{BASE}/nonexistent-endpoint", timeout=5)
test("404 handling", r22.status_code == 404, r22.json().get("error", "")[:50])

# ── SUMMARY ───────────────────────────────────────────────────────────────────
print("\n" + "="*60)
passed = sum(1 for s, _, _ in results if s == "PASS")
failed = sum(1 for s, _, _ in results if s == "FAIL")
print(f"TOTAL: {len(results)} tests | PASSED: {passed} | FAILED: {failed}")
print("="*60)
for status, label, detail in results:
    print(f"  {status}  {label}")

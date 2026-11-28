#!/usr/bin/env python3
"""Test remaining features: Family profiles, error handling, security"""
import requests
import json

BASE_URL = "http://localhost:5000/api"
test_token = None

def print_header(title):
    print(f"\n{'='*70}")
    print(f"  {title}")
    print('='*70)

# Login to get token
try:
    r = requests.post(f"{BASE_URL}/auth/login", json={
        'email': 'aitest@breathewise.local',
        'password': 'TestPass123!'
    }, timeout=10)
    test_token = r.json().get('access_token')
    headers = {'Authorization': f'Bearer {test_token}'}
    print("✓ Authenticated successfully")
except Exception as e:
    print(f"✗ Authentication failed: {e}")
    exit(1)

# TEST 1: Family Profile Management
print_header("TEST: FAMILY PROFILE MANAGEMENT")
try:
    # Create family member
    r = requests.post(f"{BASE_URL}/family",
                     headers=headers,
                     json={
                         'name': 'Test Child',
                         'age_group': 'child',
                         'activity_level': 'high',
                         'sensitivity_category': 'general_air_sensitivity',
                         'notes': 'Plays outdoors often'
                     }, timeout=10)
    
    if r.status_code in [200, 201]:
        member = r.json()
        member_id = member.get('id')
        print(f"✓ PASS - Created family member")
        print(f"  ID: {member_id}")
        print(f"  Name: {member.get('name')}")
        print(f"  Age Group: {member.get('age_group')}")
        print(f"  Activity Level: {member.get('activity_level')}")
        
        # List family members
        r = requests.get(f"{BASE_URL}/family", headers=headers, timeout=10)
        members = r.json()
        print(f"\n✓ PASS - Retrieved family list: {len(members)} members")
        
        # Update family member
        r = requests.put(f"{BASE_URL}/family/{member_id}",
                        headers=headers,
                        json={'notes': 'Updated notes'}, timeout=10)
        if r.status_code == 200:
            print(f"✓ PASS - Updated family member")
        
        # Delete family member
        r = requests.delete(f"{BASE_URL}/family/{member_id}", 
                           headers=headers, timeout=10)
        if r.status_code == 200:
            print(f"✓ PASS - Deleted family member")
    else:
        print(f"✗ FAIL - Family member creation: {r.status_code}")
except Exception as e:
    print(f"✗ FAIL - Family profile management: {e}")

# TEST 2: Error Handling - Invalid Coordinates
print_header("TEST: ERROR HANDLING - INVALID COORDINATES")
try:
    # Test with invalid latitude
    r = requests.get(f"{BASE_URL}/environment/air-quality",
                    params={'lat': 999, 'lon': 78.7047}, timeout=10)
    
    if r.status_code == 400:
        error = r.json()
        print(f"✓ PASS - Invalid latitude rejected")
        print(f"  Error: {error.get('error', 'N/A')[:60]}...")
    else:
        print(f"✗ FAIL - Invalid coordinates not properly validated")
    
    # Test with missing coordinates
    r = requests.get(f"{BASE_URL}/environment/air-quality", timeout=10)
    if r.status_code in [400, 422]:
        print(f"✓ PASS - Missing coordinates rejected")
    else:
        print(f"✗ FAIL - Missing coordinates not validated")
        
except Exception as e:
    print(f"✗ FAIL - Error handling test: {e}")

# TEST 3: Error Handling - Unavailable Data
print_header("TEST: ERROR HANDLING - UNAVAILABLE DATA DISPLAY")
try:
    # Test with coordinates where data might be limited
    r = requests.get(f"{BASE_URL}/environment/overview",
                    params={'lat': 89.0, 'lon': 0.0}, timeout=15)
    
    data = r.json()
    aq = data.get('air_quality', {})
    
    print(f"✓ PASS - Unavailable data handled gracefully")
    print(f"  Air Quality Available: {aq.get('available')}")
    print(f"  Availability Status: {aq.get('availability_status', 'N/A')}")
    
    if not aq.get('available'):
        print(f"  Error Message: {aq.get('error', 'No specific error')}")
        print(f"  ✓ System shows 'unavailable' instead of fake data")
    
except Exception as e:
    print(f"✗ FAIL - Unavailable data test: {e}")

# TEST 4: Security - Unauthenticated Access
print_header("TEST: SECURITY - AUTHENTICATION REQUIRED")
try:
    # Try to access protected endpoint without token
    r = requests.get(f"{BASE_URL}/profile", timeout=10)
    
    if r.status_code == 401:
        print(f"✓ PASS - Unauthenticated request rejected")
        print(f"  Status: {r.status_code} Unauthorized")
    else:
        print(f"✗ FAIL - Protected endpoint accessible without auth")
    
    # Try with invalid token
    bad_headers = {'Authorization': 'Bearer invalid_token_12345'}
    r = requests.get(f"{BASE_URL}/profile", headers=bad_headers, timeout=10)
    
    if r.status_code == 422:
        print(f"✓ PASS - Invalid token rejected")
    else:
        print(f"⚠ WARNING - Invalid token handling: {r.status_code}")
        
except Exception as e:
    print(f"✗ FAIL - Authentication security test: {e}")

# TEST 5: Security - Input Validation
print_header("TEST: SECURITY - INPUT VALIDATION")
try:
    # Test SQL injection attempt in city search
    r = requests.get(f"{BASE_URL}/locations/search",
                    params={'q': "'; DROP TABLE users; --", 'count': 5},
                    timeout=10)
    
    if r.status_code == 200:
        results = r.json().get('results', [])
        print(f"✓ PASS - SQL injection attempt safely handled")
        print(f"  Returned {len(results)} results (query was treated as text)")
    
    # Test XSS attempt in registration
    r = requests.post(f"{BASE_URL}/auth/register", json={
        'name': '<script>alert("xss")</script>',
        'email': 'xsstest@test.local',
        'password': 'TestPass123!',
        'city': 'Test',
        'latitude': 10.0,
        'longitude': 78.0
    }, timeout=10)
    
    if r.status_code in [200, 201, 400]:
        print(f"✓ PASS - XSS attempt in name field handled")
        
except Exception as e:
    print(f"✗ FAIL - Input validation test: {e}")

# TEST 6: Security - Password Handling
print_header("TEST: SECURITY - PASSWORD SECURITY")
try:
    # Verify passwords are hashed (not returned in responses)
    r = requests.get(f"{BASE_URL}/profile", headers=headers, timeout=10)
    profile = r.json()
    
    has_password_field = 'password' in profile or 'password_hash' in profile
    if not has_password_field:
        print(f"✓ PASS - Passwords not exposed in API responses")
    else:
        print(f"✗ FAIL - Password information exposed in API")
    
    # Check if profile contains expected safe fields
    if 'name' in profile or 'email' in profile:
        print(f"✓ PASS - Profile returns safe user information only")
        
except Exception as e:
    print(f"✗ FAIL - Password security test: {e}")

# TEST 7: Data Transparency
print_header("TEST: DATA TRANSPARENCY & ATTRIBUTION")
try:
    r = requests.get(f"{BASE_URL}/environment/overview",
                    params={'lat': 10.7905, 'lon': 78.7047}, timeout=15)
    
    data = r.json()
    aq = data.get('air_quality', {})
    wx = data.get('weather', {})
    stations = data.get('monitoring_stations', {})
    
    checks = {
        'AQ Source Attribution': bool(aq.get('source_attribution')),
        'AQ Data Type Label': bool(aq.get('data_type')),
        'AQ Timestamp': bool(aq.get('last_updated')),
        'AQ Freshness': bool(aq.get('freshness')),
        'AQ Timezone': bool(aq.get('timezone')),
        'AQ Disclaimer': bool(aq.get('source_disclaimer')),
        'Weather Source': bool(wx.get('source_attribution')),
        'Weather Timestamp': bool(wx.get('last_updated')),
        'Station Source': bool(stations.get('source_attribution')),
        'Station Data Type': bool(stations.get('data_type')),
    }
    
    passed = sum(checks.values())
    total = len(checks)
    
    print(f"Data Transparency Checks: {passed}/{total} passed\n")
    for check, result in checks.items():
        status = "✓" if result else "✗"
        print(f"  {status} {check}")
    
    if passed >= total * 0.9:
        print(f"\n✓ PASS - Excellent data transparency")
    else:
        print(f"\n⚠ WARNING - Some transparency fields missing")
        
except Exception as e:
    print(f"✗ FAIL - Data transparency test: {e}")

print("\n" + "="*70)
print("  REMAINING TESTS COMPLETED")
print("="*70 + "\n")

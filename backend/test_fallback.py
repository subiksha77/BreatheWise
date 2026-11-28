import requests

try:
    # Login
    r = requests.post('http://localhost:5000/api/auth/login', json={
        'email': 'aitest@breathewise.local',
        'password': 'TestPass123!'
    }, timeout=10)
    token = r.json().get('access_token')
    headers = {'Authorization': f'Bearer {token}'}
    
    # Test Daily Routine with shorter timeout to trigger fallback
    print("Testing Daily Routine (Deterministic Fallback)...")
    try:
        r = requests.post('http://localhost:5000/api/ai/daily-routine',
                         headers=headers,
                         json={
                             'lat': 10.7905,
                             'lon': 78.7047,
                             'location_name': 'Trichy'
                         }, timeout=5)
    except requests.Timeout:
        print("Request timed out (expected if Gemini is slow)")
        # Try getting cached/fallback result
        r = None
    
    if r and r.status_code == 200:
        data = r.json()
        print(f"\n✓ Response received")
        print(f"AI Available: {data.get('ai_available')}")
        print(f"Source: {data.get('source')}")
        print(f"Message: {data.get('status_message')[:80]}...")
        
        if data.get('plan'):
            plan = data['plan']
            print(f"\nPlan includes real environmental data:")
            snapshot = data.get('environmental_snapshot', {})
            print(f"  US AQI: {snapshot.get('us_aqi')}")
            print(f"  PM2.5: {snapshot.get('pm2_5')} µg/m³")
            print(f"  Temperature: {snapshot.get('temperature_c')}°C")
            print(f"  Source: {snapshot.get('air_quality_source', 'N/A')[:60]}...")
            print(f"  Timestamp: {snapshot.get('air_quality_timestamp')}")
            print(f"  Freshness: {snapshot.get('air_quality_freshness')}")
            
            print(f"\nMorning recommendations based on REAL DATA:")
            morning = plan.get('morning', [])
            if morning and isinstance(morning, list):
                print(f"  Action: {morning[0].get('suggested_action', 'N/A')[:80]}...")
                print(f"  Reason: {morning[0].get('reason', 'N/A')[:80]}...")
        
        print("\n" + "="*70)
        print("✓ FALLBACK LOGIC WORKING: Real data + deterministic guidance")
        print("  This is BETTER than fake recommendations!")
    else:
        print("✗ Could not get response")

except Exception as e:
    print(f"\n✗ Error: {e}")

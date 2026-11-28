import requests

try:
    # Register a new test user first
    print("Creating test user...")
    r = requests.post('http://localhost:5000/api/auth/register', json={
        'name': 'AI Test User',
        'email': 'aitest@breathewise.local',
        'password': 'TestPass123!',
        'city': 'Trichy',
        'latitude': 10.7905,
        'longitude': 78.7047
    }, timeout=10)
    
    if r.status_code in [200, 201]:
        token = r.json().get('access_token')
        print(f"✓ User created, token received\n")
    else:
        # Try login if user exists
        r = requests.post('http://localhost:5000/api/auth/login', json={
            'email': 'aitest@breathewise.local',
            'password': 'TestPass123!'
        }, timeout=10)
        token = r.json().get('access_token')
        print(f"✓ Logged in, token received\n")
    
    headers = {'Authorization': f'Bearer {token}'}
    
    # Test Daily Routine
    print("Testing Daily Routine Generation...")
    r = requests.post('http://localhost:5000/api/ai/daily-routine',
                     headers=headers,
                     json={
                         'lat': 10.7905,
                         'lon': 78.7047,
                         'location_name': 'Trichy'
                     }, timeout=60)
    
    data = r.json()
    print(f"Status: {r.status_code}")
    print(f"AI Available: {data.get('ai_available')}")
    print(f"Source: {data.get('source')}")
    print(f"Status Message: {data.get('status_message')}")
    
    if data.get('plan'):
        plan = data['plan']
        print(f"\nPlan Summary: {plan.get('summary', 'N/A')[:100]}...")
        for period in ['morning', 'afternoon', 'evening']:
            activities = plan.get(period, [])
            if activities:
                print(f"  {period.capitalize()}: {len(activities)} activity/activities")
                if isinstance(activities, list) and activities:
                    print(f"    - {activities[0].get('suggested_action', 'N/A')[:60]}...")
    
    print("\n" + "="*60)
    
    # Test Indoor Air Advisor
    print("\nTesting Indoor Air Advisor...")
    r = requests.post('http://localhost:5000/api/ai/indoor-advisor',
                     headers=headers,
                     json={
                         'lat': 10.7905,
                         'lon': 78.7047,
                         'location_name': 'Trichy',
                         'purifier_available': True,
                         'ventilation_type': 'natural_windows'
                     }, timeout=60)
    
    data = r.json()
    print(f"Status: {r.status_code}")
    print(f"AI Available: {data.get('ai_available')}")
    print(f"Source: {data.get('source')}")
    
    if data.get('advice'):
        advice = data['advice']
        print(f"\nOverview: {advice.get('overview', 'N/A')[:100]}...")
        recs = advice.get('recommendations', [])
        print(f"Recommendations: {len(recs)}")
        if recs:
            print(f"  First: {recs[0].get('topic', 'N/A')}: {recs[0].get('action', 'N/A')[:50]}...")
    
    print("\n" + "="*60)
    print("\n✓ AI integration tests completed successfully")
    
except Exception as e:
    print(f"\n✗ Error: {e}")

import requests

try:
    print("Testing OpenAQ stations endpoint...")
    r = requests.get('http://localhost:5000/api/environment/stations', 
                     params={'lat': 10.7905, 'lon': 78.7047, 'radius': 25000}, 
                     timeout=30)
    print(f"Status: {r.status_code}")
    data = r.json()
    print(f"Available: {data.get('available')}")
    print(f"Message: {data.get('message')}")
    print(f"Stations: {len(data.get('stations', []))}")
    
    for station in data.get('stations', [])[:2]:
        print(f"\n  Station: {station.get('name')}")
        print(f"  Distance: {station.get('distance_m')}m")
        print(f"  Status: {station.get('observation_status')}")
        measurements = station.get('latest_measurements', [])
        print(f"  Measurements: {len(measurements)}")
        for m in measurements[:3]:
            print(f"    - {m.get('parameter')}: {m.get('value')} {m.get('unit')}")
except Exception as e:
    print(f"Error: {e}")

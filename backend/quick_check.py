import requests
import json

try:
    r = requests.get('http://localhost:5000/api/health', timeout=5)
    print("Health Check:")
    print(json.dumps(r.json(), indent=2))
    print("\n" + "="*60)
    
    # Test Trichy air quality
    r = requests.get('http://localhost:5000/api/environment/air-quality', 
                     params={'lat': 10.7905, 'lon': 78.7047}, timeout=15)
    data = r.json()
    print("\nTrichy Air Quality:")
    print(f"Available: {data.get('available')}")
    print(f"US AQI: {data.get('current', {}).get('us_aqi')}")
    print(f"PM2.5: {data.get('current', {}).get('pm2_5')}")
    print(f"Source: {data.get('source_attribution')}")
    print(f"Last Updated: {data.get('last_updated')}")
    
except Exception as e:
    print(f"Error: {e}")

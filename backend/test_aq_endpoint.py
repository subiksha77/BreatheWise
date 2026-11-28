import requests
import json

r = requests.get('http://localhost:5000/api/environment/air-quality',
                params={'lat': 10.7905, 'lon': 78.7047}, timeout=20)

print(f"Status: {r.status_code}")
data = r.json()

print(f"\nKeys in response: {list(data.keys())}")
print(f"\nCPCB AQI key present: {'cpcb_aqi' in data}")

if 'cpcb_aqi' in data:
    cpcb = data['cpcb_aqi']
    print(f"\nCPCB AQI Data:")
    print(json.dumps(cpcb, indent=2))
else:
    print("\n✗ CPCB AQI not in response")
    print(f"\nFull response keys: {data.keys()}")

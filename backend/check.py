import requests, json
r = requests.get("http://localhost:5000/api/environment/air-quality?lat=10.7905&lon=78.7047", timeout=15)
d = r.json()
print("Keys:", list(d.keys()))
print("Has cpcb_aqi:", 'cpcb_aqi' in d)
if 'cpcb_aqi' in d: print("CPCB data:", json.dumps(d['cpcb_aqi'], indent=2))

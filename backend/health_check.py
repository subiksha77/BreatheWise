import requests
import sys

try:
    r = requests.get('http://localhost:5000/api/health', timeout=5)
    print(f"Status: {r.status_code}")
    print(f"JSON: {r.json}")
except Exception as e:
    print(f"Error: {e}")
    sys.exit(1)
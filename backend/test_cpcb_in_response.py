#!/usr/bin/env python3
"""Test if CPCB AQI appears in API response."""
import requests
import json
import sys

def test_cpcb_in_api():
    """Test CPCB AQI in the air quality API response."""
    url = "http://localhost:5000/api/environment/air-quality"
    params = {"lat": 10.7905, "lon": 78.7047}  # Trichy
    
    print(f"Testing: {url}")
    print(f"Parameters: {params}")
    print("-" * 60)
    
    try:
        response = requests.get(url, params=params, timeout=15)
        print(f"Status Code: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print(f"\nResponse keys: {list(data.keys())}")
            
            if 'cpcb_aqi' in data:
                print("\n✓ CPCB AQI key FOUND in response!")
                print(f"\nCPCB AQI data:")
                print(json.dumps(data['cpcb_aqi'], indent=2))
                return True
            else:
                print("\n✗ CPCB AQI key NOT FOUND in response")
                print("\nFull response structure:")
                print(json.dumps(data, indent=2, default=str))
                return False
        else:
            print(f"Error: {response.text}")
            return False
            
    except Exception as e:
        print(f"Exception: {e}")
        return False

if __name__ == "__main__":
    success = test_cpcb_in_api()
    sys.exit(0 if success else 1)

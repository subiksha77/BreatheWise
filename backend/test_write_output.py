#!/usr/bin/env python3
"""Test CPCB AQI in API response and write to file."""
import requests
import json
import sys

def main():
    url = "http://localhost:5000/api/environment/air-quality"
    params = {"lat": 10.7905, "lon": 78.7047}  # Trichy
    
    try:
        response = requests.get(url, params=params, timeout=15)
        data = response.json()
        
        with open("test_output.txt", "w") as f:
            f.write(f"Status: {response.status_code}\n")
            f.write(f"Keys: {list(data.keys())}\n")
            f.write(f"Has cpcb_aqi: {'cpcb_aqi' in data}\n\n")
            if 'cpcb_aqi' in data:
                f.write(f"CPCB AQI data:\n{json.dumps(data['cpcb_aqi'], indent=2)}\n")
            else:
                f.write(f"Full response:\n{json.dumps(data, indent=2, default=str)}\n")
        
        print("Test completed. Check test_output.txt for results.")
        return 0 if 'cpcb_aqi' in data else 1
        
    except Exception as e:
        with open("test_output.txt", "w") as f:
            f.write(f"Error: {str(e)}\n")
        print(f"Error: {e}")
        return 1

if __name__ == "__main__":
    sys.exit(main())

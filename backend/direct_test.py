#!/usr/bin/env python3
"""Direct test of CPCB AQI in API response using Flask test client."""
import sys
import json

# Import the Flask app
from app import create_app

def test_cpcb_direct():
    """Test CPCB AQI using Flask test client."""
    app = create_app()
    client = app.test_client()
    
    print("Testing /api/environment/air-quality endpoint...")
    print("=" * 60)
    
    # Test with Trichy coordinates
    response = client.get('/api/environment/air-quality?lat=10.7905&lon=78.7047')
    
    print(f"Status Code: {response.status_code}")
    
    if response.status_code == 200:
        data = response.get_json()
        print(f"\nResponse keys: {list(data.keys())}")
        
        if 'cpcb_aqi' in data:
            print("\n✓ SUCCESS: CPCB AQI key FOUND in response!")
            print(f"\nCPCB AQI data:")
            print(json.dumps(data['cpcb_aqi'], indent=2))
            return True
        else:
            print("\n✗ FAILURE: CPCB AQI key NOT FOUND in response")
            print("\nAvailable keys in response:")
            for key in data.keys():
                print(f"  - {key}")
            return False
    else:
        print(f"\n✗ FAILURE: Got status code {response.status_code}")
        print(f"Response: {response.get_data(as_text=True)}")
        return False

if __name__ == "__main__":
    try:
        success = test_cpcb_direct()
        sys.exit(0 if success else 1)
    except Exception as e:
        print(f"\n✗ Exception occurred: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

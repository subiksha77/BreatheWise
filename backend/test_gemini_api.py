#!/usr/bin/env python3
"""
Gemini API Integration Test
Tests API key format, authentication, and actual generation
"""
import os
import requests
from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(__file__), ".env"))

print("="*70)
print("GEMINI API INTEGRATION TEST")
print("="*70)

# TEST 1: Check API Key Configuration
print("\n[TEST 1] API Key Configuration")
gemini_key = os.getenv("GEMINI_API_KEY", "").strip()
google_key = os.getenv("GOOGLE_API_KEY", "").strip()
model = os.getenv("GEMINI_MODEL", "").strip()

print(f"  GEMINI_API_KEY configured: {bool(gemini_key)}")
print(f"  GOOGLE_API_KEY configured: {bool(google_key)}")
print(f"  Configured model: {model or 'Not set'}")

# Use whichever key is configured
api_key = gemini_key or google_key

if not api_key:
    print("\n✗ FAIL: No API key configured")
    exit(1)

# TEST 2: Try native Gemini REST API with correct authentication
print("\n[TEST 2] Native Gemini REST API Test")
print("  Testing with x-goog-api-key header authentication...")

# Use the correct Gemini API endpoint
model = model or "gemini-3.1-flash-lite"
url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"

headers = {
    "Content-Type": "application/json",
    "x-goog-api-key": api_key,
}

payload = {
    "contents": [{
        "parts": [{
            "text": "Reply with just the word OK and nothing else."
        }]
    }],
    "generationConfig": {
        "temperature": 0.1,
        "maxOutputTokens": 10
    }
}

try:
    response = requests.post(url, headers=headers, json=payload, timeout=(10, 15))
    print(f"  Status Code: {response.status_code}")
    
    if response.status_code == 200:
        data = response.json()
        candidates = data.get('candidates', [])
        if candidates:
            text = candidates[0].get('content', {}).get('parts', [{}])[0].get('text', '')
            print(f"  Response: {text}")
            print(f"\n✓ PASS: Gemini API Working!")
            print(f"  Model: gemini-2.0-flash-exp")
        else:
            print(f"  Response data: {data}")
            print(f"\n⚠ WARNING: Got 200 but no candidates")
    elif response.status_code == 400:
        print(f"\n✗ FAIL: Bad Request (400) - Check model name or payload")
    elif response.status_code in [401, 403]:
        print(f"\n✗ FAIL: Authentication Error ({response.status_code})")
        print(f"  Your API key may be invalid or not authorized for this API")
    elif response.status_code == 404:
        print(f"\n✗ FAIL: Model Not Found (404)")
        print(f"  Try a different model name")
    elif response.status_code == 429:
        print(f"  Error: Rate Limited")
        print(f"\n⚠ WARNING: Rate limit exceeded")
    else:
        print(f"  Error: {response.text[:200]}")
        print(f"\n✗ FAIL: HTTP {response.status_code}")
except requests.Timeout:
    print(f"\n✗ FAIL: Request timed out after 30 seconds")
except Exception as e:
    print(f"\n✗ FAIL: {e}")

# TEST 3: List available models
print("\n[TEST 3] List Available Models")
try:
    list_url = "https://generativelanguage.googleapis.com/v1beta/models"
    response = requests.get(
        list_url,
        headers={"x-goog-api-key": api_key},
        timeout=(10, 15),
    )
    
    if response.status_code == 200:
        models = response.json().get('models', [])
        print(f"  Found {len(models)} models")
        gemini_models = [m['name'] for m in models if 'gemini' in m['name'].lower()]
        print(f"  Gemini models available:")
        for model_name in gemini_models[:5]:
            print(f"    - {model_name}")
        print(f"\n✓ Model list retrieved successfully")
    else:
        print(f"  Could not list models: {response.status_code}")
except Exception as e:
    print(f"  Model listing failed: {type(e).__name__}")

print("\n" + "="*70)
print("GEMINI API TEST COMPLETED")
print("="*70)

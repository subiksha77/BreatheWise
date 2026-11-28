import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path(__file__).with_name(".env"))

gemini_key = os.getenv("GEMINI_API_KEY", "").strip()
print(f"Gemini API Key configured: {bool(gemini_key)}")

# Test a quick API call
if gemini_key and gemini_key != "your_google_gemini_api_key":
    try:
        from google import genai
        from google.genai import types
        client = genai.Client(
            api_key=gemini_key,
            http_options=types.HttpOptions(timeout=15000),
        )
        response = client.models.generate_content(
            model=os.getenv("GEMINI_MODEL", "gemini-3.1-flash-lite"),
            contents="Say 'Hello' in one word only.",
            config=types.GenerateContentConfig(temperature=0.1)
        )
        print(f"\n✓ Gemini API Test: SUCCESS")
        print(f"Response: {response.text}")
    except Exception as e:
        print(f"\n✗ Gemini API Test: FAILED ({type(e).__name__})")
else:
    print("\n✗ No valid Gemini API key configured")

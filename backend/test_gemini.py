"""Test Gemini JSON generation in isolation"""
import sys
sys.path.insert(0, '.')
from dotenv import load_dotenv
load_dotenv()
import os, json
from google import genai
from google.genai import types

key = os.getenv('GEMINI_API_KEY', '')
model = os.getenv('GEMINI_MODEL', 'gemini-3.8-flash')
client = genai.Client(api_key=key)

prompt = 'Return JSON with keys: summary (string), morning (array), afternoon (array), evening (array), night (array), family_notes (array). Keep it very short.'

try:
    r = client.models.generate_content(
        model=model,
        contents=prompt,
        config=types.GenerateContentConfig(response_mime_type='application/json', temperature=0.3)
    )
    parsed = json.loads(r.text)
    print('SUCCESS - Gemini JSON response keys:', list(parsed.keys()))
    print('Morning items:', len(parsed.get('morning', [])))
except Exception as e:
    print('FAILED:', type(e).__name__, str(e)[:400])

import requests
from src.config import settings
from src.logger import logger

def probe():
    api_key = settings.FATHOM_API_KEY
    
    endpoints = [
        ("https://api.fathom.video/v1/recordings", {"Authorization": f"Bearer {api_key}"}),
        ("https://api.fathom.video/v1/recordings", {"X-Api-Key": api_key}),
        ("https://api.fathom.ai/v1/recordings", {"Authorization": f"Bearer {api_key}"}),
        ("https://api.fathom.ai/v1/recordings", {"X-Api-Key": api_key}),
        ("https://api.fathom.ai/external/v1/meetings", {"Authorization": f"Bearer {api_key}"}),
        ("https://api.fathom.ai/external/v1/meetings", {"X-Api-Key": api_key}),
        ("https://api.fathom.ai/v1/meetings", {"Authorization": f"Bearer {api_key}"}),
    ]

    print(f"Testing API Key: {api_key[:5]}...{api_key[-5:]}")

    for url, headers in endpoints:
        print(f"\n--- Testing {url} ---")
        print(f"Headers keys: {list(headers.keys())}")
        try:
            resp = requests.get(url, headers=headers, timeout=10)
            print(f"Status: {resp.status_code}")
            print(f"Response Headers: {resp.headers}")
            print(f"Response: {resp.text}")
        except Exception as e:
            print(f"Error: {e}")

if __name__ == "__main__":
    probe()

import requests
from src.config import settings
from src.logger import logger

def check_specific_id(call_id):
    logger.info(f"Checking access for ID: {call_id}")
    
    headers = {
        "X-Api-Key": settings.FATHOM_API_KEY,
        "Authorization": f"Bearer {settings.FATHOM_API_KEY}",
        "Content-Type": "application/json",
        "User-Agent": "FathomRAG/1.0"
    }

    # Potential endpoints for a specific ID
    endpoints = [
        f"https://api.fathom.ai/external/v1/meetings/{call_id}",
        f"https://api.fathom.ai/v1/recordings/{call_id}",
        f"https://api.fathom.video/v1/recordings/{call_id}",
        f"https://api.fathom.ai/v1/meetings/{call_id}"
    ]

    for url in endpoints:
        logger.info(f"Probing: {url}")
        try:
            # Try with X-Api-Key first
            h = headers.copy()
            del h['Authorization']
            resp = requests.get(url, headers=h)
            logger.info(f"[X-Api-Key] Status: {resp.status_code}")
            
            if resp.status_code == 200:
                logger.info(f"SUCCESS! Found data: {resp.json().keys()}")
                return

            # Try with Bearer Token
            h = headers.copy()
            del h['X-Api-Key']
            resp = requests.get(url, headers=h)
            logger.info(f"[Bearer] Status: {resp.status_code}")
            
            if resp.status_code == 200:
                logger.info(f"SUCCESS! Found data: {resp.json().keys()}")
                return
                
        except Exception as e:
            logger.error(f"Error probing {url}: {e}")

if __name__ == "__main__":
    check_specific_id("552897393")

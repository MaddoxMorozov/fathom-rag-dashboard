import requests
from src.config import settings
from src.logger import logger

def check_identity():
    api_key = settings.FATHOM_API_KEY
    url = "https://api.fathom.ai/external/v1/users/me" # Hypothetical, need to verify if exists
    # Also valid: https://api.fathom.ai/v1/users/me
    
    headers = {
        "Authorization": f"Bearer {api_key}",
        "X-Api-Key": api_key
    }
    
    logger.info(f"Checking identity for key: {api_key[:5]}...")
    
    try:
        # Try finding a "Who am I" endpoint
        # Common variations
        endpoints = [
            # Fathom AI / Video candidates
            "https://api.fathom.ai/external/v1/users/me",
            "https://api.fathom.ai/v1/users/me",
            "https://api.fathom.ai/v1/account",
            "https://api.fathom.ai/external/v1/account",
            # Fathom Analytics candidates (just in case of mixup)
            "https://api.usefathom.com/v1/account",
        ]
        
        for ep in endpoints:
            logger.info(f"Probing {ep}")
            resp = requests.get(ep, headers={"X-Api-Key": api_key})
            logger.info(f"Status: {resp.status_code}")
            if resp.status_code == 200:
                logger.info(f"Identity: {resp.json()}")
                return

    except Exception as e:
        logger.error(f"Error: {e}")

if __name__ == "__main__":
    check_identity()

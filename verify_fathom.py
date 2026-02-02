from src.fathom_client import fathom_client
from src.logger import logger
from src.config import settings
import sys
import requests

def verify():
    # Validated from docs: https://api.fathom.ai/external/v1
    endpoints = [
        "https://api.fathom.ai/external/v1/meetings"
    ]
    
    headers = {
        "X-Api-Key": settings.FATHOM_API_KEY,
        "Content-Type": "application/json",
        "User-Agent": "FathomRAG/1.0"
    }

    for url in endpoints:
        logger.info(f"Verifying against: {url}")
        try:
            params = {
                "limit": 100,
                "calendar_invitees_domains_type": "all"
            }
            # params = {} # simplistic approach
            logger.info(f"Querying with params: {params}")
            resp = requests.get(url, headers=headers, params=params)
            logger.info(f"Status: {resp.status_code}")
            if resp.status_code == 200:
                data = resp.json()
                recs = []
                if isinstance(data, list):
                    recs = data
                elif isinstance(data, dict):
                    recs = data.get('recordings') or data.get('meetings') or data.get('items') or [] # Handle all keys
                
                
                if not recs and isinstance(data, dict):
                    logger.info(f"Empty results. Available keys in response: {list(data.keys())}")
                    # logger.info(f"Raw response: {data}")

                logger.info(f"Success! Found {len(recs)} items.")
                if recs:
                    logger.info(f"Sample: {recs[0]}")
                    
                    # Try to fetch transcript for the first recording
                    if recs[0].get('recording_id'):
                        rid = recs[0].get('recording_id')
                        logger.info(f"Attempting to fetch transcript for Recording ID: {rid}")
                        t_url = f"https://api.fathom.ai/external/v1/recordings/{rid}/transcript"
                        # Try external/v1 if v1 fails or vice versa, but let's stick to what we know works for auth or try standard list
                        # Actually let's just try the client logic: /recordings/{id}/transcript
                        
                        try:
                            t_resp = requests.get(t_url, headers=headers)
                            logger.info(f"Transcript Status: {t_resp.status_code}")
                            if t_resp.status_code == 200:
                                logger.info("Transcript fetch successful!")
                                logger.info(f"Transcript Snippet: {str(t_resp.json())[:200]}")
                            else:
                                logger.error(f"Transcript fetch failed: {t_resp.text}")
                        except Exception as te:
                            logger.error(f"Transcript exception: {te}")
            else:
                logger.error(f"Failed. Response: {resp.text}")
        except Exception as e:
            logger.error(f"Exception: {e}")

if __name__ == "__main__":
    verify()

import requests
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type
from .config import settings
from .logger import logger

class FathomClient:
    def __init__(self):
        self.api_key = settings.FATHOM_API_KEY
        self.base_url = settings.FATHOM_API_URL
        self.headers = {
            "X-Api-Key": self.api_key, # Fathom specific
            "Content-Type": "application/json",
            "User-Agent": "FathomRAG/1.0"
        }
        
        if not self.api_key or "your_fathom_api_key_here" in self.api_key:
            logger.warning("Fathom API Key is not set or is strict default. API calls will fail.")

    @retry(
        stop=stop_after_attempt(3), 
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type(requests.RequestException)
    )
    def list_recordings(self, limit: int = 20):
        """
        Fetches a list of recent recordings.
        Note: Fathom API might not support 'limit' directly in all endpoints, 
        adjusting query params based on standard patterns or specific docs.
        """
        # Documentation points to /meetings
        url = f"{self.base_url}/meetings"
        logger.info(f"Fetching recordings from {url}")
        
        try:
            params = {
                "limit": limit, 
                "calendar_invitees_domains_type": "all"
            }
            response = requests.get(url, headers=self.headers, params=params)
            response.raise_for_status()
            data = response.json()
            # API usually returns {"meetings": [...]} or {"items": [...]}
            # Handle list directly or dict with keys
            if isinstance(data, list):
                recordings = data
            else:
                 recordings = data.get("meetings") or data.get("items") or data.get("recordings") or []
            logger.info(f"Found {len(recordings)} recordings")
            return recordings[:limit]
        except Exception as e:
            logger.error(f"Error fetching recordings: {e}")
            raise

    @retry(
        stop=stop_after_attempt(3), 
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type(requests.RequestException)
    )
    def get_transcript(self, recording_id: str):
        """
        Fetches the transcript for a specific recording.
        Endpoint: /recordings/{id}/transcript
        """
        url = f"{self.base_url}/recordings/{recording_id}/transcript"
        logger.info(f"Fetching transcript for {recording_id}")
        
        try:
            response = requests.get(url, headers=self.headers)
            response.raise_for_status()
            # Transcript might be plain text or JSON depending on the endpoint variant
            # If it's the 'transcript' endpoint, it often returns the full object
            return response.json()
        except Exception as e:
            logger.error(f"Error fetching transcript for {recording_id}: {e}")
            raise

fathom_client = FathomClient()

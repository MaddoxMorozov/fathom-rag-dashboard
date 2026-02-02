import json
import os
from .config import settings
from .logger import logger

class StorageManager:
    def __init__(self):
        self.state_file = settings.STATE_FILE
        self.transcript_dir = settings.TRANSCRIPT_DIR
        self.processed_ids = self._load_state()

    def _load_state(self):
        if os.path.exists(self.state_file):
            try:
                with open(self.state_file, 'r') as f:
                    return set(json.load(f))
            except Exception as e:
                logger.error(f"Failed to load state file: {e}")
                return set()
        return set()

    def _save_state(self):
        try:
            with open(self.state_file, 'w') as f:
                json.dump(list(self.processed_ids), f)
        except Exception as e:
            logger.error(f"Failed to save state file: {e}")

    def is_processed(self, recording_id: str) -> bool:
        return recording_id in self.processed_ids

    def mark_processed(self, recording_id: str):
        self.processed_ids.add(recording_id)
        self._save_state()

    def save_transcript(self, recording_id: str, transcript_data: dict | str):
        """
        Saves transcript data to a file.
        Adjusts format based on whether input is string or dict.
        """
        filename = os.path.join(self.transcript_dir, f"{recording_id}.txt")
        
        try:
            content = ""
            if isinstance(transcript_data, str):
                content = transcript_data
            elif isinstance(transcript_data, (dict, list)):
                # If it's a list of utterances, format it nicely
                if isinstance(transcript_data, list):
                     for item in transcript_data:
                         speaker = item.get('speaker', 'Unknown')
                         text = item.get('text', '')
                         content += f"{speaker}: {text}\n"
                # If it's a dict, check for known keys like 'transcript' or 'utterances'
                elif isinstance(transcript_data, dict):
                     if 'transcript' in transcript_data and isinstance(transcript_data['transcript'], str):
                         content = transcript_data['transcript']
                     elif 'utterances' in transcript_data:
                         for item in transcript_data['utterances']:
                             speaker = item.get('speaker', 'Unknown')
                             text = item.get('text', '')
                             content += f"{speaker}: {text}\n"
                     else:
                         content = json.dumps(transcript_data, indent=2)
            
            with open(filename, 'w', encoding='utf-8') as f:
                f.write(content)
            
            logger.info(f"Saved transcript for {recording_id} to {filename}")
            return True
        except Exception as e:
            logger.error(f"Failed to save transcript for {recording_id}: {e}")
            return False

storage_manager = StorageManager()

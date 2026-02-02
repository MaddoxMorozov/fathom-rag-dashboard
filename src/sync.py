import os
import json
from datetime import datetime
from .config import settings
from .logger import logger
from .fathom_client import fathom_client
from .rag_engine import rag_engine

class SyncManager:
    def __init__(self):
        settings.ensure_dirs()
        self.transcript_dir = settings.TRANSCRIPT_DIR
        self.meetings_index_path = settings.MEETINGS_INDEX_PATH
        self.meetings_index = self._load_meetings_index()

    def _load_meetings_index(self) -> dict:
        """Load existing meetings index or create empty."""
        if os.path.exists(self.meetings_index_path):
            try:
                with open(self.meetings_index_path, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception as e:
                logger.warning(f"Failed to load meetings index: {e}")
        return {}

    def _save_meetings_index(self):
        """Save meetings index to disk."""
        try:
            with open(self.meetings_index_path, "w", encoding="utf-8") as f:
                json.dump(self.meetings_index, f, indent=2, default=str)
        except Exception as e:
            logger.error(f"Failed to save meetings index: {e}")

    def get_all_meetings(self) -> list:
        """Return list of all meetings with metadata."""
        return list(self.meetings_index.values())

    def get_meeting(self, recording_id: str) -> dict | None:
        """Get single meeting metadata by ID."""
        return self.meetings_index.get(str(recording_id))

    def get_all_participants(self) -> list:
        """Get list of all unique participants across all meetings."""
        participants = set()
        for meeting in self.meetings_index.values():
            for p in meeting.get("participants", []):
                participants.add(p)
        return sorted(list(participants))

    def _clean_name(self, name_or_email: str) -> str | None:
        """Extract a readable name from a string (name or email)."""
        if not name_or_email:
            return None
        
        # If it looks like an email, parse it
        if "@" in name_or_email and "." in name_or_email:
            # Check if it's "Name <email>" format
            if "<" in name_or_email and ">" in name_or_email:
                return name_or_email.split("<")[0].strip()
            
            # Pure email: "amit.roy@example.com"
            email_part = name_or_email.split("@")[0]
            # Convert "amit.roychowdhury" -> "Amit Roychowdhury"
            clean = " ".join(word.capitalize() for word in email_part.replace(".", " ").replace("_", " ").replace("-", " ").split())
            return clean
            
        return name_or_email

    def sync_all(self):
        """
        Main sync loop:
        1. List recordings
        2. For each:
           - Fetch transcript
           - Extract metadata
           - Save to file
           - Update meetings index
           - Ingest to RAG
        """
        logger.info("Starting synchronization...")
        
        try:
            recordings = fathom_client.list_recordings(limit=100)
            
            if not recordings:
                logger.warning("No recordings found to sync.")
                return {"new": 0, "skipped": 0, "errors": 0}

            stats = {"new": 0, "skipped": 0, "errors": 0}

            for rec in recordings:
                try:
                    rid = str(rec.get("recording_id"))
                    if not rid:
                        continue

                    # Extract metadata from Fathom API response
                    title = rec.get("title") or rec.get("meeting_title") or "Untitled Meeting"
                    created_at = rec.get("created_at") or rec.get("date")
                    duration = rec.get("duration_seconds") or rec.get("duration") or 0
                    url = rec.get("url") or rec.get("meeting_url") or ""
                    
                    # Extract participants from multiple possible sources
                    participants = set()  # Use set to avoid duplicates
                    
                    # 1. From attendees/participants field
                    attendees = rec.get("attendees") or rec.get("participants") or []
                    for att in attendees:
                        if isinstance(att, dict):
                            raw_name = att.get("display_name") or att.get("name") or att.get("email")
                            clean_name = self._clean_name(raw_name)
                            if clean_name:
                                participants.add(clean_name)
                        elif isinstance(att, str):
                            clean_name = self._clean_name(att)
                            if clean_name:
                                participants.add(clean_name)
                    
                    # 2. From calendar_invitees field (includes all invitees, even non-speakers)
                    calendar_invitees = rec.get("calendar_invitees") or []
                    for invitee in calendar_invitees:
                        if isinstance(invitee, dict):
                            raw_name = invitee.get("display_name") or invitee.get("name") or invitee.get("email")
                            clean_name = self._clean_name(raw_name)
                            if clean_name:
                                participants.add(clean_name)
                        elif isinstance(invitee, str):
                            clean_name = self._clean_name(invitee)
                            if clean_name:
                                participants.add(clean_name)
                    
                    participants = list(sorted(participants))  # Convert back to sorted list

                    # Define file path
                    safe_title = "".join([c for c in title if c.isalpha() or c.isdigit() or c==' ']).rstrip()
                    filename = f"{rid}_{safe_title.replace(' ', '_')}.txt"
                    filepath = os.path.join(self.transcript_dir, filename)

                    logger.info(f"Processing: {title} ({rid})")

                    # Fetch Transcript
                    t_data = fathom_client.get_transcript(rid)
                    
                    # Extract text and additional participants from transcript
                    full_text = ""
                    if t_data and "transcript" in t_data:
                        for entry in t_data["transcript"]:
                            speaker = entry.get("speaker", {}).get("display_name", "Unknown")
                            text = entry.get("text", "")
                            full_text += f"{speaker}: {text}\n"
                            # Add speaker to participants if not already there
                            if speaker != "Unknown" and speaker not in participants:
                                participants.append(speaker)
                    
                    if not full_text:
                        logger.warning(f"No text content for {rid}. Skipping.")
                        stats["errors"] += 1
                        continue

                    # Save transcript to file
                    with open(filepath, "w", encoding="utf-8") as f:
                        f.write(full_text)
                    logger.info(f"Saved transcript to {filepath}")

                    # Count chunks (approximate by splitting)
                    chunk_count = len(full_text) // 1000 + 1

                    # Update meetings index
                    self.meetings_index[rid] = {
                        "recording_id": rid,
                        "title": title,
                        "created_at": created_at,
                        "duration_seconds": duration,
                        "participants": participants,
                        "url": url,
                        "transcript_path": filepath,
                        "chunk_count": chunk_count,
                        "synced_at": datetime.now().isoformat()
                    }

                    # Ingest to RAG
                    meta = {
                        "title": title,
                        "recording_id": rid,
                        "url": url,
                        "created_at": created_at,
                        "participants": participants
                    }
                    success = rag_engine.ingest_transcript(rid, full_text, metadata=meta)
                    
                    if success:
                        stats["new"] += 1
                    else:
                        stats["errors"] += 1

                except Exception as e:
                    logger.error(f"Error processing recording {rec.get('recording_id')}: {e}")
                    stats["errors"] += 1
            
            # Save updated index
            self._save_meetings_index()
            logger.info(f"Sync complete. Stats: {stats}")
            return stats

        except Exception as e:
            logger.error(f"Sync failed: {e}")
            return {"new": 0, "skipped": 0, "errors": 1}

sync_manager = SyncManager()

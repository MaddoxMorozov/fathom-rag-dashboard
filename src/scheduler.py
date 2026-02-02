from apscheduler.schedulers.blocking import BlockingScheduler
from .config import settings
from .logger import logger
from .fathom_client import fathom_client
from .storage import storage_manager
from .rag_engine import rag_engine
import os

def process_recording(recording):
    r_id = recording.get("id")
    if not r_id:
        logger.warning(f"Skipping recording with no ID: {recording}")
        return

    if storage_manager.is_processed(r_id):
        logger.debug(f"Recording {r_id} already processed. Skipping.")
        return

    logger.info(f"Processing new recording: {r_id}")
    
    try:
        # 1. Fetch
        transcript_data = fathom_client.get_transcript(r_id)
        
        # 2. Save to Disk
        # This formats the transcript and saves it
        success_save = storage_manager.save_transcript(r_id, transcript_data)
        
        if success_save:
            # 3. Read back to get clean text for RAG (ensuring consistency)
            # Alternatively we could refactor storage to return the text
            file_path = os.path.join(settings.TRANSCRIPT_DIR, f"{r_id}.txt")
            with open(file_path, 'r', encoding='utf-8') as f:
                clean_text = f.read()
            
            # 4. Ingest into RAG
            metadata = {
                "title": recording.get("title", "Untitled"),
                "date": recording.get("created_at", ""),
                "recording_id": r_id
            }
            success_rag = rag_engine.ingest_transcript(r_id, clean_text, metadata)
            
            if success_rag:
                # 5. Mark Complete
                storage_manager.mark_processed(r_id)
                logger.info(f"Successfully processed recording {r_id}")
            else:
                logger.error(f"Failed to ingest recording {r_id} into RAG")
        else:
            logger.error(f"Failed to save recording {r_id} to disk")

    except Exception as e:
        logger.error(f"Error processing recording {r_id}: {e}")

def sync_job():
    """
    Main synchronization job.
    """
    logger.info("Starting sync job...")
    try:
        recordings = fathom_client.list_recordings()
        logger.info(f"Found {len(recordings)} total recordings in check")
        
        for rec in recordings:
            process_recording(rec)
            
        logger.info("Sync job completed.")
    except Exception as e:
        logger.error(f"Sync job failed: {e}")

def start_scheduler():
    scheduler = BlockingScheduler()
    # Add job to run immediately on startup
    scheduler.add_job(sync_job, 'date', run_date=None)  # run_date=None means 'now' for date trigger? No, 'date' with no date...
    # Actually for "run now" we can just call it once before start, or use a trigger.
    # We'll schedule it interval, but call it once manually or use 'next_run_time'
    
    scheduler.add_job(sync_job, 'interval', minutes=settings.SYNC_INTERVAL_MINUTES)
    
    logger.info(f"Scheduler started. Syncing every {settings.SYNC_INTERVAL_MINUTES} minutes.")
    
    # Run once at startup
    sync_job()
    
    try:
        scheduler.start()
    except (KeyboardInterrupt, SystemExit):
        logger.info("Scheduler stopped.")

"""
Fathom RAG Dashboard - FastAPI Web Server

Provides API endpoints and serves the frontend dashboard.
"""
import os
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, HTMLResponse
from pydantic import BaseModel
from typing import Optional
from datetime import datetime

from .config import settings
from .logger import logger
from .sync import sync_manager
from .rag_engine import rag_engine


# Request/Response Models
class ChatRequest(BaseModel):
    question: str
    recording_ids: list[str] = []  # Empty = search all


class ChatResponse(BaseModel):
    answer: str
    recording_ids: list[str]


class SyncResponse(BaseModel):
    status: str
    stats: dict


# Global sync state
sync_state = {
    "is_syncing": False,
    "last_sync": None,
    "last_stats": {}
}


from apscheduler.schedulers.asyncio import AsyncIOScheduler

# Initialize scheduler
scheduler = AsyncIOScheduler()

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown events."""
    logger.info("Starting Fathom RAG Dashboard...")
    
    # Schedule initial sync to run immediately in background
    logger.info("Scheduling initial background sync...")
    scheduler.add_job(run_sync_background)
    sync_state["last_sync"] = datetime.now().isoformat()
    
    # Start scheduler for periodic sync
    logger.info("Starting background sync scheduler (30 min interval)")
    scheduler.add_job(run_sync_background, 'interval', minutes=30)
    scheduler.start()
    
    yield
    
    logger.info("Shutting down Fathom RAG Dashboard...")
    scheduler.shutdown()


app = FastAPI(
    title="Fathom RAG Dashboard",
    description="Browse and chat with your Fathom meeting transcripts",
    version="1.0.0",
    lifespan=lifespan
)

# Mount static files
static_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "static")
if os.path.exists(static_path):
    app.mount("/static", StaticFiles(directory=static_path), name="static")


# ============================================================
# Frontend Routes
# ============================================================

@app.get("/", response_class=HTMLResponse)
async def serve_dashboard():
    """Serve the main dashboard HTML."""
    index_path = os.path.join(static_path, "index.html")
    if os.path.exists(index_path):
        return FileResponse(index_path)
    return HTMLResponse("<h1>Fathom RAG Dashboard</h1><p>Static files not found.</p>")


# ============================================================
# API Routes
# ============================================================

@app.get("/api/meetings")
async def list_meetings(
    search: Optional[str] = None,
    participant: Optional[str] = None
):
    """List all meetings with optional filters."""
    meetings = sync_manager.get_all_meetings()
    
    # Filter by search term
    if search:
        search_lower = search.lower()
        meetings = [m for m in meetings if search_lower in m.get("title", "").lower()]
    
    # Filter by participant
    if participant:
        meetings = [m for m in meetings 
                    if participant in m.get("participants", [])]
    
    # Sort by date (newest first)
    meetings.sort(key=lambda x: x.get("created_at", ""), reverse=True)
    
    return {"meetings": meetings, "total": len(meetings)}


@app.get("/api/meetings/{recording_id}")
async def get_meeting(recording_id: str):
    """Get single meeting details."""
    meeting = sync_manager.get_meeting(recording_id)
    if not meeting:
        raise HTTPException(status_code=404, detail="Meeting not found")
    return meeting


@app.get("/api/meetings/{recording_id}/transcript")
async def get_transcript(recording_id: str):
    """Get transcript text for a meeting."""
    meeting = sync_manager.get_meeting(recording_id)
    if not meeting:
        raise HTTPException(status_code=404, detail="Meeting not found")
    
    transcript_path = meeting.get("transcript_path")
    if not transcript_path or not os.path.exists(transcript_path):
        raise HTTPException(status_code=404, detail="Transcript file not found")
    
    with open(transcript_path, "r", encoding="utf-8") as f:
        content = f.read()
    
    return {"recording_id": recording_id, "transcript": content}


@app.get("/api/participants")
async def list_participants():
    """Get all unique participants across meetings."""
    participants = sync_manager.get_all_participants()
    return {"participants": participants}


@app.post("/api/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """Chat with selected meetings (or all if none selected)."""
    if not request.question.strip():
        raise HTTPException(status_code=400, detail="Question cannot be empty")
    
    if request.recording_ids:
        # Query specific meetings
        answer = rag_engine.query_meetings(
            request.question, 
            request.recording_ids
        )
    else:
        # Query all meetings
        answer = rag_engine.query(request.question)
    
    return ChatResponse(
        answer=answer,
        recording_ids=request.recording_ids
    )


def run_sync_background():
    """Background sync task."""
    global sync_state
    sync_state["is_syncing"] = True
    try:
        stats = sync_manager.sync_all()
        sync_state["last_stats"] = stats
        sync_state["last_sync"] = datetime.now().isoformat()
    finally:
        sync_state["is_syncing"] = False


@app.post("/api/sync", response_model=SyncResponse)
async def trigger_sync(background_tasks: BackgroundTasks):
    """Trigger a manual sync."""
    if sync_state["is_syncing"]:
        return SyncResponse(status="already_syncing", stats=sync_state["last_stats"])
    
    background_tasks.add_task(run_sync_background)
    return SyncResponse(status="started", stats={})


@app.get("/api/status")
async def get_status():
    """Get sync status and stats."""
    meetings = sync_manager.get_all_meetings()
    return {
        "is_syncing": sync_state["is_syncing"],
        "last_sync": sync_state["last_sync"],
        "last_stats": sync_state["last_stats"],
        "total_meetings": len(meetings),
        "total_participants": len(sync_manager.get_all_participants())
    }

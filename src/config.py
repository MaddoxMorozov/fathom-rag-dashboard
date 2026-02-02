from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field
import os

class Settings(BaseSettings):
    # Fathom Config
    FATHOM_API_KEY: str = Field(..., description="Fathom API Key")
    FATHOM_API_URL: str = "https://api.fathom.ai/external/v1"
    
    # Storage Config
    DATA_DIR: str = "data"
    TRANSCRIPT_DIR: str = os.path.join("data", "transcripts")
    STATE_FILE: str = os.path.join("data", "state.json")
    MEETINGS_INDEX_PATH: str = os.path.join("data", "meetings.json")
    
    # RAG / Vector DB Config
    QDRANT_PATH: str = os.path.join("data", "qdrant_db")
    COLLECTION_NAME: str = "fathom_transcripts"
    
    # =================================================================
    # EMBEDDING CONFIG - Change this to switch embedding providers
    # =================================================================
    # Options: "huggingface" (local, free) or "openai" or "google"
    EMBEDDING_PROVIDER: str = "huggingface"
    
    # HuggingFace embedding model (used when EMBEDDING_PROVIDER="huggingface")
    # Popular options: "all-MiniLM-L6-v2", "all-mpnet-base-v2", "paraphrase-MiniLM-L6-v2"
    HF_EMBEDDING_MODEL: str = "all-MiniLM-L6-v2"
    
    # Google embedding model (used when EMBEDDING_PROVIDER="google")
    GOOGLE_EMBEDDING_MODEL: str = "models/embedding-001"
    
    # OpenAI embedding model (used when EMBEDDING_PROVIDER="openai")
    OPENAI_EMBEDDING_MODEL: str = "text-embedding-3-small"
    
    # =================================================================
    # LLM CONFIG - Change this to switch LLM providers
    # =================================================================
    # Options: "google" or "openai"
    LLM_PROVIDER: str = "google"
    
    # Google LLM model name
    # Options: "gemini-3-flash-preview", "gemini-2.0-flash", "gemini-1.5-flash", "gemini-1.5-pro"
    GOOGLE_LLM_MODEL: str = "gemini-3-flash-preview"
    
    # OpenAI LLM model name
    # Options: "gpt-4o", "gpt-4o-mini", "gpt-4-turbo", "gpt-3.5-turbo"
    OPENAI_LLM_MODEL: str = "gpt-4o-mini"
    
    # LLM Temperature (0 = deterministic, 1 = creative)
    LLM_TEMPERATURE: float = 0.0
    
    # =================================================================
    # API KEYS - Set these in your .env file
    # =================================================================
    OPENAI_API_KEY: str | None = None
    GOOGLE_API_KEY: str | None = None
    
    # Scheduler Config
    SYNC_INTERVAL_MINUTES: int = 60

    model_config = SettingsConfigDict(
        env_file=".env", 
        env_file_encoding="utf-8",
        extra="ignore"
    )

    def ensure_dirs(self):
        os.makedirs(self.TRANSCRIPT_DIR, exist_ok=True)
        os.makedirs(os.path.dirname(self.STATE_FILE), exist_ok=True)
        os.makedirs(self.QDRANT_PATH, exist_ok=True)

settings = Settings()
settings.ensure_dirs()

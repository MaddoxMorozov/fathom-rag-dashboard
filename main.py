"""
Fathom RAG Service - Main Entry Point

Run modes:
  python main.py           # Start web dashboard (default)
  python main.py --cli     # Interactive CLI mode
  python main.py --scheduler  # Background scheduler mode
"""
import sys
import os

def main():
    from src.logger import logger
    from src.config import settings
    
    logger.info("Starting Fathom RAG Service")
    
    if not settings.FATHOM_API_KEY:
        logger.critical("FATHOM_API_KEY is not set! Please configure it in .env")
        return
    
    # Parse command line args
    mode = "web"
    if len(sys.argv) > 1:
        if sys.argv[1] == "--cli":
            mode = "cli"
        elif sys.argv[1] == "--scheduler":
            mode = "scheduler"
    
    if mode == "cli":
        # Interactive CLI mode
        from src.sync import sync_manager
        from src.rag_engine import rag_engine
        
        logger.info("Running initial sync...")
        sync_manager.sync_all()
        
        print("\n--- Fathom RAG Interface ---")
        print("Type 'exit' to quit.")
        
        while True:
            try:
                query = input("\nAsk a question about your meetings: ")
                if query.lower() in ['exit', 'quit']:
                    break
                    
                response = rag_engine.query(query)
                print(f"\nAI: {response}")
            except KeyboardInterrupt:
                break
    
    elif mode == "scheduler":
        # Background scheduler mode
        from src.scheduler import start_scheduler
        start_scheduler()
    
    else:
        # Web dashboard mode (default)
        import uvicorn
        
        port = int(os.environ.get("PORT", 8000))
        logger.info(f"Starting web dashboard on http://localhost:{port}")
        
        uvicorn.run(
            "src.web:app",
            host="0.0.0.0",
            port=port,
            reload=False,
            log_level="info"
        )

if __name__ == "__main__":
    main()

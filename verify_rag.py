from src.rag_engine import rag_engine
from src.logger import logger
import sys

def verify_rag():
    logger.info("Testing RAG Engine with configured provider...")
    
    try:
        # Test Embedding
        logger.info("1. Testing Embeddings...")
        test_text = "This is a test sentence for embedding."
        vector = rag_engine.embeddings.embed_query(test_text)
        if vector and len(vector) > 0:
            logger.info(f"Success! Generated embedding vector of length {len(vector)}")
        else:
            logger.error("Failed to generate embedding.")
            sys.exit(1)

        # Test LLM
        logger.info("2. Testing LLM Generation...")
        test_msg = "Hello, are you working?"
        response = rag_engine.llm.invoke(test_msg)
        if response and response.content:
            logger.info(f"Success! LLM Responded: {response.content}")
        else:
            logger.error("LLM returned empty response.")
            sys.exit(1)
            
        logger.info("RAG Engine Verification Complete.")
        
    except Exception as e:
        logger.error(f"RAG Verification Failed: {e}")
        sys.exit(1)

if __name__ == "__main__":
    verify_rag()

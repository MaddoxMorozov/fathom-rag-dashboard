import os
from typing import List
from qdrant_client import QdrantClient
from qdrant_client.http import models
from langchain_openai import OpenAIEmbeddings, ChatOpenAI
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_google_genai import ChatGoogleGenerativeAI, GoogleGenerativeAIEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.documents import Document
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from .config import settings
from .logger import logger

# Embedding dimension mapping for different models
EMBEDDING_DIMS = {
    "all-MiniLM-L6-v2": 384,
    "all-mpnet-base-v2": 768,
    "paraphrase-MiniLM-L6-v2": 384,
    "text-embedding-3-small": 1536,
    "text-embedding-3-large": 3072,
    "models/embedding-001": 768,
}

class RagEngine:
    def __init__(self):
        self.initialized = False
        self.client = None
        self.embeddings = None
        self.llm = None
        self.collection_name = None
        self.embedding_dim = 384

    def _lazy_init(self):
        """Initialize components if not already initialized."""
        if self.initialized:
            return

        logger.info("Initializing RagEngine components lazily...")
        
        # Initialize Qdrant
        self.client = QdrantClient(path=settings.QDRANT_PATH)
        self.collection_name = settings.COLLECTION_NAME
        
        # Initialize Embeddings based on config
        self._init_embeddings()
        
        # Initialize LLM based on config
        self._init_llm()
        
        self._ensure_collection()
        self.initialized = True
        logger.info("RagEngine initialization complete.")
    
    def _init_embeddings(self):
        """Initialize embeddings based on EMBEDDING_PROVIDER setting."""
        provider = settings.EMBEDDING_PROVIDER.lower()
        
        if provider == "huggingface":
            model = settings.HF_EMBEDDING_MODEL
            logger.info(f"Using HuggingFace Embeddings ({model})")
            self.embeddings = HuggingFaceEmbeddings(model_name=model)
            self.embedding_dim = EMBEDDING_DIMS.get(model, 384)
        elif provider == "openai":
            model = settings.OPENAI_EMBEDDING_MODEL
            logger.info(f"Using OpenAI Embeddings ({model})")
            self.embeddings = OpenAIEmbeddings(model=model)
            self.embedding_dim = EMBEDDING_DIMS.get(model, 1536)
        elif provider == "google":
            model = settings.GOOGLE_EMBEDDING_MODEL
            logger.info(f"Using Google Embeddings ({model})")
            self.embeddings = GoogleGenerativeAIEmbeddings(
                model=model, 
                google_api_key=settings.GOOGLE_API_KEY
            )
            self.embedding_dim = EMBEDDING_DIMS.get(model, 768)
        else:
            raise ValueError(f"Unknown EMBEDDING_PROVIDER: {provider}")
    
    def _init_llm(self):
        """Initialize LLM based on LLM_PROVIDER setting."""
        provider = settings.LLM_PROVIDER.lower()
        temp = settings.LLM_TEMPERATURE
        
        if provider == "google":
            model = settings.GOOGLE_LLM_MODEL
            logger.info(f"Using Google LLM ({model})")
            self.llm = ChatGoogleGenerativeAI(
                model=model, 
                temperature=temp, 
                google_api_key=settings.GOOGLE_API_KEY
            )
        elif provider == "openai":
            model = settings.OPENAI_LLM_MODEL
            logger.info(f"Using OpenAI LLM ({model})")
            self.llm = ChatOpenAI(model=model, temperature=temp)
        else:
            raise ValueError(f"Unknown LLM_PROVIDER: {provider}")

    def _ensure_collection(self):
        """Creates the collection if it doesn't exist."""
        # Using a simple try/check mechanism or explicit get_collection
        collections = self.client.get_collections().collections
        exists = any(c.name == self.collection_name for c in collections)
        
        if not exists:
            logger.info(f"Creating Qdrant collection: {self.collection_name}")
            self.client.create_collection(
                collection_name=self.collection_name,
                vectors_config=models.VectorParams(
                    size=self.embedding_dim,
                    distance=models.Distance.COSINE
                )
            )

    def ingest_transcript(self, recording_id: str, text: str, metadata: dict = None):
        """
        Splits transcript into chunks and indexes them.
        """
        self._lazy_init()
        logger.info(f"Ingesting transcript {recording_id} into RAG")
        
        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000,
            chunk_overlap=200
        )
        
        # Prepare metadata
        base_metadata = {"recording_id": recording_id}
        if metadata:
            base_metadata.update(metadata)

        docs = [
            Document(page_content=chunk, metadata=base_metadata) 
            for chunk in text_splitter.split_text(text)
        ]
        
        # Embed and Upsert
        # We can implement batching here for efficiency if needed
        # Langchain vectorstore wrapper is easier but doing it manually gives control
        
        try:
            texts = [d.page_content for d in docs]
            metadatas = [d.metadata for d in docs]
            ids = [abs(hash(f"{recording_id}_{i}")) for i in range(len(docs))]  # Qdrant needs int or UUID
            
            # Batch processing to respect rate limits
            batch_size = 10
            import time
            
            for i in range(0, len(texts), batch_size):
                batch_texts = texts[i:i + batch_size]
                batch_ids = ids[i:i + batch_size]
                batch_metas = metadatas[i:i + batch_size]
                
                if i > 0:
                    logger.info("Sleeping to respect rate limits...")
                    time.sleep(2) # Sleep 2s between batches

                vectors = self.embeddings.embed_documents(batch_texts)
                
                points = [
                    models.PointStruct(
                        id=id,
                        vector=vector,
                        payload={"text": text, **meta}
                    )
                    for id, vector, text, meta in zip(batch_ids, vectors, batch_texts, batch_metas)
                ]
                
                self.client.upsert(
                    collection_name=self.collection_name,
                    points=points
                )
            
            logger.info(f"Successfully ingested {len(docs)} chunks for {recording_id}")
            return True
        except Exception as e:
            logger.error(f"Error ingesting transcript {recording_id}: {e}")
            return False

    def query(self, question: str, k: int = 4):
        """
        Retrieves context and generates an answer.
        """
        self._lazy_init()
        logger.info(f"Querying RAG: {question}")
        
        try:
            # 1. Embed Query
            query_vector = self.embeddings.embed_query(question)
            
            # 2. Search Qdrant (use query_points for newer qdrant-client versions)
            search_result = self.client.query_points(
                collection_name=self.collection_name,
                query=query_vector,
                limit=k
            )
            
            context_text = "\n\n".join([hit.payload.get("text", "") for hit in search_result.points])
            
            if not context_text:
                return "I couldn't find any relevant information in the transcripts."

            # 3. Generate Answer
            template = """Answer the question based only on the following context:

{context}

Question: {question}
"""
            prompt = ChatPromptTemplate.from_template(template)
            chain = prompt | self.llm | StrOutputParser()
            
            response = chain.invoke({"context": context_text, "question": question})
            return response

        except Exception as e:
            logger.error(f"Error querying RAG: {e}")
            return f"Error processing your question: {e}"

    def query_meetings(self, question: str, recording_ids: list[str], k: int = 4):
        """
        Query specific meetings only (multi-select support).
        
        Args:
            question: The question to answer
            recording_ids: List of recording IDs to search within
            k: Number of chunks to retrieve
        """
        self._lazy_init()
        logger.info(f"Querying RAG (filtered by {len(recording_ids)} meetings): {question}")
        
        try:
            # 1. Embed Query
            query_vector = self.embeddings.embed_query(question)
            
            # 2. Build filter for specific meetings
            query_filter = None
            if recording_ids:
                query_filter = models.Filter(
                    must=[
                        models.FieldCondition(
                            key="recording_id",
                            match=models.MatchAny(any=recording_ids)
                        )
                    ]
                )
            
            # 3. Search Qdrant with filter
            search_result = self.client.query_points(
                collection_name=self.collection_name,
                query=query_vector,
                query_filter=query_filter,
                limit=k
            )
            
            context_text = "\n\n".join([hit.payload.get("text", "") for hit in search_result.points])
            
            # Include meeting titles in context for clarity
            meeting_titles = list(set([hit.payload.get("title", "Unknown") for hit in search_result.points]))
            
            if not context_text:
                return "I couldn't find any relevant information in the selected transcripts."

            # 4. Generate Answer
            template = """Answer the question based only on the following context from these meetings: {meetings}

{context}

Question: {question}
"""
            prompt = ChatPromptTemplate.from_template(template)
            chain = prompt | self.llm | StrOutputParser()
            
            response = chain.invoke({
                "context": context_text, 
                "question": question,
                "meetings": ", ".join(meeting_titles)
            })
            return response
            
        except Exception as e:
            logger.error(f"Error querying RAG (filtered): {e}")
            return f"Error processing your question: {e}"

rag_engine = RagEngine()

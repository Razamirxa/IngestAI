"""
Configuration settings for IngestAI application.
"""
import os
from dataclasses import dataclass
from typing import Optional


@dataclass
class VectorDBConfig:
    """Vector database configuration."""
    # Pinecone settings
    pinecone_api_key: Optional[str] = None
    pinecone_environment: str = "us-east-1"
    pinecone_index_name: str = "ingestai-index"
    
    # Qdrant settings
    qdrant_url: str = "http://localhost:6333"
    qdrant_api_key: Optional[str] = None
    qdrant_collection_name: str = "ingestai-collection"


@dataclass
class LLMConfig:
    """LLM configuration."""
    openai_api_key: Optional[str] = None
    model_name: str = "gpt-4o-mini"
    embedding_model: str = "text-embedding-3-small"
    temperature: float = 0.7
    max_tokens: int = 2000


@dataclass
class AppConfig:
    """Application configuration."""
    chunk_size: int = 1000
    chunk_overlap: int = 200
    max_file_size_mb: int = 50
    supported_extensions: tuple = (".pdf", ".docx", ".doc", ".txt", ".md", ".csv", ".json")


def load_config_from_env():
    """Load configuration from environment variables."""
    vector_config = VectorDBConfig(
        pinecone_api_key=os.getenv("PINECONE_API_KEY"),
        pinecone_environment=os.getenv("PINECONE_ENVIRONMENT", "us-east-1"),
        pinecone_index_name=os.getenv("PINECONE_INDEX_NAME", "ingestai-index"),
        qdrant_url=os.getenv("QDRANT_URL", "http://localhost:6333"),
        qdrant_api_key=os.getenv("QDRANT_API_KEY"),
        qdrant_collection_name=os.getenv("QDRANT_COLLECTION_NAME", "ingestai-collection"),
    )
    
    llm_config = LLMConfig(
        openai_api_key=os.getenv("OPENAI_API_KEY"),
        model_name=os.getenv("LLM_MODEL", "gpt-4o-mini"),
        embedding_model=os.getenv("EMBEDDING_MODEL", "text-embedding-3-small"),
        temperature=float(os.getenv("LLM_TEMPERATURE", "0.7")),
        max_tokens=int(os.getenv("LLM_MAX_TOKENS", "2000")),
    )
    
    app_config = AppConfig(
        chunk_size=int(os.getenv("CHUNK_SIZE", "1000")),
        chunk_overlap=int(os.getenv("CHUNK_OVERLAP", "200")),
        max_file_size_mb=int(os.getenv("MAX_FILE_SIZE_MB", "50")),
    )
    
    return vector_config, llm_config, app_config

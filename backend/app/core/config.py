"""
VaaniRAG — Core Configuration
Loads all settings from environment variables with sensible defaults.
"""
from pydantic_settings import BaseSettings
from pydantic import Field
from functools import lru_cache
from typing import Literal


class Settings(BaseSettings):
    # STT
    sarvam_api_key: str = Field(default="", env="SARVAM_API_KEY")
    sarvam_api_url: str = Field(
        default="https://api.sarvam.ai/speech-to-text", env="SARVAM_API_URL"
    )

    # LLM
    gemini_api_key: str = Field(default="", env="GEMINI_API_KEY")
    gemini_model: str = Field(default="gemini-1.5-flash", env="GEMINI_MODEL")

    # Embeddings
    embedding_model: str = Field(
        default="sentence-transformers/all-MiniLM-L6-v2", env="EMBEDDING_MODEL"
    )
    embedding_batch_size: int = Field(default=64, env="EMBEDDING_BATCH_SIZE")

    # Vector DB
    vector_db_path: str = Field(default="./data/index", env="VECTOR_DB_PATH")
    vector_db_type: Literal["faiss"] = Field(default="faiss", env="VECTOR_DB_TYPE")

    # Retrieval
    top_k: int = Field(default=5, env="TOP_K")
    similarity_threshold: float = Field(default=0.35, env="SIMILARITY_THRESHOLD")
    hybrid_alpha: float = Field(default=0.7, env="HYBRID_ALPHA")  # 0=BM25 only, 1=vector only

    # Chunking
    chunking_strategy: Literal["sentence", "token", "overlap", "metadata", "hybrid"] = Field(
        default="hybrid", env="CHUNKING_STRATEGY"
    )
    chunk_size: int = Field(default=256, env="CHUNK_SIZE")
    chunk_overlap: int = Field(default=32, env="CHUNK_OVERLAP")

    # Dataset
    dataset_name: str = Field(default="ai4bharat/MSMARCO-XI", env="DATASET_NAME")
    dataset_split: str = Field(default="train", env="DATASET_SPLIT")
    dataset_max_records: int = Field(default=50000, env="DATASET_MAX_RECORDS")

    # Server
    backend_host: str = Field(default="0.0.0.0", env="BACKEND_HOST")
    backend_port: int = Field(default=8000, env="BACKEND_PORT")
    frontend_url: str = Field(default="http://localhost:5173", env="FRONTEND_URL")
    log_level: str = Field(default="INFO", env="LOG_LEVEL")
    environment: str = Field(default="development", env="ENVIRONMENT")

    # Guardrails
    guardrail_min_similarity: float = Field(default=0.30, env="GUARDRAIL_MIN_SIMILARITY")
    guardrail_max_query_length: int = Field(default=500, env="GUARDRAIL_MAX_QUERY_LENGTH")

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        extra = "ignore"


@lru_cache()
def get_settings() -> Settings:
    return Settings()

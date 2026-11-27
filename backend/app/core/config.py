from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Document Intelligence Assistant"
    api_prefix: str = "/api"
    database_url: str = "sqlite:///./document_assistant.db"
    upload_dir: Path = Path("uploads")
    chroma_dir: Path = Path("chroma_db")
    max_upload_bytes: int = 25 * 1024 * 1024
    chunk_size: int = 900
    chunk_overlap: int = 150
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3.2"
    ollama_timeout_seconds: float = 90.0
    ollama_temperature: float = 0.2
    retrieval_top_k: int = 5
    retrieval_min_similarity: float = 0.30
    cors_origins: str = "http://localhost:5173"
    log_level: str = "INFO"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    @property
    def allowed_origins(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()

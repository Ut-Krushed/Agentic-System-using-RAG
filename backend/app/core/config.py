from functools import lru_cache
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict
BACKEND_ROOT = Path(__file__).resolve().parents[2]
class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")
    environment: str = "development"; log_level: str = "INFO"; backend_cors_origins: str = "http://localhost:5173"; max_upload_size_mb: int = 20
    jwt_secret_key: str = "replace-with-a-long-random-secret"; jwt_algorithm: str = "HS256"; access_token_expire_minutes: int = 30
    bootstrap_admin_email: str | None = None; bootstrap_admin_password: str | None = None; bootstrap_admin_tenant_id: str = "default"
    openai_api_key: str | None = None; openai_chat_model: str = "gpt-4o"; openai_embedding_model: str = "text-embedding-3-small"; max_retrieval_retries: int = 2
    tavily_api_key: str | None = None; tavily_max_results: int = 5; pinecone_api_key: str | None = None; pinecone_index_name: str = "enterprise-rag"; retrieval_top_k: int = 8; chunk_size: int = 1000; chunk_overlap: int = 150
    rate_limit_requests: int = 60; rate_limit_window_seconds: int = 60
    database_path: Path = BACKEND_ROOT / "data" / "documents.sqlite3"; upload_dir: Path = BACKEND_ROOT / "data" / "uploads"
    @property
    def cors_origins(self) -> list[str]: return [origin.strip() for origin in self.backend_cors_origins.split(",") if origin.strip()]
@lru_cache
def get_settings() -> Settings: return Settings()

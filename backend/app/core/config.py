"""
Centralized application configuration, loaded from environment variables
(see /.env.example at the repo root).
"""
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    APP_ENV: str = "development"
    APP_SECRET_KEY: str = "change-me"
    APP_PORT: int = 8000

    DATABASE_URL: str = "postgresql://kb_admin:change-me@localhost:5432/kb_chatbot"

    JWT_SECRET_KEY: str = "change-me"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    VECTOR_DB_PROVIDER: str = "chroma"
    CHROMA_PERSIST_DIR: str = "/data/chroma"
    QDRANT_URL: str | None = None
    QDRANT_PERSIST_DIR: str = "/data/qdrant"
    QDRANT_API_KEY: str | None = None
    QDRANT_COLLECTION_NAME: str = "kb_chunks"
    PINECONE_API_KEY: str | None = None
    PINECONE_ENVIRONMENT: str | None = None

    LLM_PROVIDER: str = "openai"
    # Embeddings are intentionally configured separately from chat generation.
    # Keeping this local by default avoids blocking uploads when Ollama is not
    # reachable from the worker container.
    EMBEDDING_PROVIDER: str = "local"
    OLLAMA_URL: str = "http://localhost:11434"
    OLLAMA_EMBEDDING_TIMEOUT_SECONDS: float = 10.0
    OPENAI_API_KEY: str | None = None
    ANTHROPIC_API_KEY: str | None = None
    COHERE_API_KEY: str | None = None

    REDIS_URL: str = "redis://localhost:6379/0"

    UPLOAD_DIR: str = "/data/uploads"
    S3_BUCKET: str | None = None
    AWS_ACCESS_KEY_ID: str | None = None
    AWS_SECRET_ACCESS_KEY: str | None = None
    AWS_REGION: str = "us-east-1"


settings = Settings()

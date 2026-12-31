from pydantic_settings import BaseSettings

def _normalize_database_url(url: str) -> str:
    """Normalize PostgreSQL and SQLite URLs to async SQLAlchemy driver schemes."""
    if url.startswith("postgres://"):
        return url.replace("postgres://", "postgresql+asyncpg://", 1)
    if url.startswith("postgresql://"):
        return url.replace("postgresql://", "postgresql+asyncpg://", 1)
    if url.startswith("sqlite:///"):
        return url.replace("sqlite:///", "sqlite+aiosqlite:///", 1)
    if url.startswith("sqlite://"):
        return url.replace("sqlite://", "sqlite+aiosqlite://", 1)
    return url

class Settings(BaseSettings):
    PROJECT_NAME: str = "Enterprise RAG API"
    VERSION: str = "1.0.0"

    # Database (supports PostgreSQL for production and SQLite for demo deployment)
    POSTGRES_USER: str = "postgres"
    POSTGRES_PASSWORD: str = "postgres"
    POSTGRES_HOST: str = "db"
    POSTGRES_PORT: str = "5432"
    POSTGRES_DB: str = "rag_db"
    DATABASE_URL: str = ""

    # Redis & Celery (optional when SYNC_INGESTION=true for demo deployment)
    REDIS_URL: str = ""
    CELERY_BROKER_URL: str = ""
    CELERY_RESULT_BACKEND: str = ""

    # Feature flag: execute document ingestion synchronously (no Redis/Celery required)
    SYNC_INGESTION: bool = False

    def __init__(self, **values):
        super().__init__(**values)
        if not self.DATABASE_URL:
            self.DATABASE_URL = f"postgresql+asyncpg://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
        else:
            self.DATABASE_URL = _normalize_database_url(self.DATABASE_URL)

        if self.REDIS_URL:
            if not self.CELERY_BROKER_URL:
                self.CELERY_BROKER_URL = self.REDIS_URL
            if not self.CELERY_RESULT_BACKEND:
                self.CELERY_RESULT_BACKEND = self.REDIS_URL

    # Security
    SECRET_KEY: str = "super-secret-key-please-change-in-production"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440
    JWT_ALGORITHM: str = "HS256"
    ALLOWED_CORS_ORIGINS: str = "http://localhost:3000"

    # Model & Vector DB
    OPENAI_API_KEY: str = ""
    DEFAULT_EMBEDDING_MODEL: str = "text-embedding-3-small"
    GEMINI_EMBEDDING_MODEL: str = "gemini-embedding-001"
    DEFAULT_GENERATION_MODEL: str = "gemini-2.5-flash"
    VECTOR_STORE_TYPE: str = "faiss"  # pinecone | faiss
    GEMINI_API_KEY: str = ""

    PINECONE_API_KEY: str = ""
    PINECONE_ENVIRONMENT: str = ""
    PINECONE_INDEX_NAME: str = "rag-index"

    UPLOAD_DIR: str = "/tmp/rag_uploads"
    FAISS_INDEX_PATH: str = "/app/storage/faiss_index"
    MAX_UPLOAD_SIZE_MB: int = 50

    class Config:
        env_file = ".env"

settings = Settings()

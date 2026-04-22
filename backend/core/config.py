from pydantic_settings import BaseSettings
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent.parent

class Settings(BaseSettings):
    APP_NAME: str = "ACGA v4.0"
    VERSION: str = "4.0.0"
    DEBUG: bool = True

    DATABASE_URL: str = "postgresql://postgres:acga123@localhost:5432/acgadb"
    MLFLOW_TRACKING_URI: str = "sqlite:///mlflow.db"

    SECRET_KEY: str = "acga-dev-secret-key-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    OPENSEARCH_URL: str = "http://localhost:9200"
    OPENSEARCH_ENABLED: bool = False   # set True when OpenSearch is running

    class Config:
        env_file = ".env"

settings = Settings()

from functools import lru_cache
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[3]

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=(ROOT / ".env", ROOT / "backend" / ".env"), extra="ignore")
    groq_api_key: str = ""
    groq_model: str = "openai/gpt-oss-120b"
    mongodb_uri: str = "mongodb://localhost:27017"
    mongodb_database: str = "documind"
    qdrant_url: str = "local"
    qdrant_api_key: str = ""
    qdrant_collection: str = "documind_chunks"
    qdrant_path: Path = ROOT / "storage" / "qdrant"
    embedding_model: str = "BAAI/bge-small-en-v1.5"
    embedding_dimension: int = 384
    upload_chunk_size: int = 8 * 1024 * 1024
    max_upload_size: int = 2 * 1024 * 1024 * 1024
    chunk_size: int = 1200
    chunk_overlap: int = 180
    frontend_origin: str = "http://localhost:5173"
    frontend_url: str = "https://cognitchat.vercel.app"
    tesseract_cmd: str = ""
    storage_dir: Path = ROOT / "storage"
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_username: str = ""
    smtp_password: str = ""
    smtp_from_email: str = ""
    smtp_use_tls: bool = True
    resend_api_key: str = ""
    resend_from_email: str = ""
    brevo_api_key: str = ""
    brevo_from_email: str = ""
    brevo_from_name: str = "CognitChat"
    otp_expiry_minutes: int = 10
    otp_resend_cooldown_seconds: int = 60
    otp_max_attempts: int = 5
    super_admin_email: str = ""
    super_admin_password: str = ""
    tavily_api_key: str = ""

@lru_cache
def get_settings() -> Settings:
    s = Settings()
    if not s.qdrant_path.is_absolute():
        s.qdrant_path = (ROOT / s.qdrant_path).resolve()
    (s.storage_dir / "uploads").mkdir(parents=True, exist_ok=True)
    (s.storage_dir / "temporary").mkdir(parents=True, exist_ok=True)
    s.qdrant_path.mkdir(parents=True, exist_ok=True)
    return s

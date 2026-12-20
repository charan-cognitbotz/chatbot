from pymongo import MongoClient
from qdrant_client import QdrantClient
import logging
from .core.config import get_settings

settings = get_settings()
mongo = MongoClient(settings.mongodb_uri, serverSelectionTimeoutMS=3000)
db = mongo[settings.mongodb_database]
qdrant = QdrantClient(path=str(settings.qdrant_path)) if settings.qdrant_url.lower() in {"local", "embedded"} else QdrantClient(url=settings.qdrant_url, api_key=settings.qdrant_api_key or None)
log = logging.getLogger(__name__)

def init_indexes():
    try:
        db.documents.create_index("upload_id", unique=True)
        db.documents.create_index("status")
        db.messages.create_index([("session_id", 1), ("created_at", 1)])
        db.chat_sessions.create_index("updated_at")
        db.users.create_index("email", unique=True, sparse=True)
        db.users.create_index("phone", unique=True, sparse=True)
        db.users.create_index("username", unique=True, sparse=True)
        db.auth_sessions.create_index("token_hash", unique=True)
        db.auth_sessions.create_index("expires_at", expireAfterSeconds=0)
        db.otp_challenges.create_index("expires_at", expireAfterSeconds=0)
        db.otp_challenges.create_index([("email", 1), ("purpose", 1)])
        db.reset_tokens.create_index("expires_at", expireAfterSeconds=0)
    except Exception as exc:
        log.warning("MongoDB indexes unavailable during startup: %s", exc)

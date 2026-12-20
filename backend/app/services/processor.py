import logging
import fitz
import pytesseract
from PIL import Image
from qdrant_client.models import Distance, VectorParams, PointStruct
from ..database import db, qdrant
from ..core.config import get_settings
from .chunking import chunk_pages

log = logging.getLogger(__name__)
_model = None

def model():
    global _model
    if _model is None:
        from fastembed import TextEmbedding
        _model = TextEmbedding(model_name=get_settings().embedding_model)
    return _model

def ensure_collection(dim: int):
    s = get_settings()
    try: qdrant.get_collection(s.qdrant_collection)
    except Exception: qdrant.create_collection(s.qdrant_collection, vectors_config=VectorParams(size=dim, distance=Distance.COSINE))

def process_document(document_id: str, path: str):
    s = get_settings(); record = db.documents.find_one({"document_id": document_id})
    if s.tesseract_cmd:
        pytesseract.pytesseract.tesseract_cmd = s.tesseract_cmd
    try:
        db.documents.update_one({"document_id": document_id}, {"$set": {"status": "processing"}})
        pages = []
        with fitz.open(path) as pdf:
            page_count = len(pdf)
            for i, page in enumerate(pdf):
                text = page.get_text("text").strip()
                if len(text) < 30:
                    try:
                        pix = page.get_pixmap(matrix=fitz.Matrix(1.5, 1.5), alpha=False)
                        image = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
                        text = pytesseract.image_to_string(image, config="--psm 3")
                    except Exception as exc: log.warning("OCR failed page %s: %s", i + 1, exc)
                pages.append((i + 1, text))
        chunks = chunk_pages(pages, s.chunk_size, s.chunk_overlap, document_id)
        if chunks:
            embeddings = list(model().embed([c.text for c in chunks], batch_size=32))
            if not embeddings or len(embeddings[0]) != s.embedding_dimension:
                raise ValueError(f"Embedding dimension mismatch: expected {s.embedding_dimension}, got {len(embeddings[0]) if embeddings else 0}")
            ensure_collection(len(embeddings[0]))
            points = [PointStruct(id=abs(hash(c.chunk_id)), vector=e.tolist(), payload={"document_id": document_id, "document_name": record["filename"], "page_number": c.page_number, "chunk_id": c.chunk_id, "chunk_text": c.text, "upload_id": record["upload_id"], "user_id": record["user_id"]}) for c, e in zip(chunks, embeddings)]
            for i in range(0, len(points), 128): qdrant.upsert(s.qdrant_collection, points[i:i+128], wait=True)
        db.documents.update_one({"document_id": document_id}, {"$set": {"status": "ready", "page_count": page_count, "chunk_count": len(chunks)}})
    except Exception as exc:
        log.exception("Processing failed")
        db.documents.update_one({"document_id": document_id}, {"$set": {"status": "failed", "error": str(exc)}})

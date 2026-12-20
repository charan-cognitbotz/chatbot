from datetime import datetime, timezone
import uuid
from groq import Groq
from ..core.config import get_settings
from ..database import db, qdrant
from .processor import model
from .web_search import needs_web_search, search_web

SYSTEM_PROMPT = """You are CognitChat, a friendly and precise AI assistant powered by Cognitbotz.
When greeting a user, welcome them to CognitChat (never refer to DocuMind or DocuMind College).
For normal conversation, answer naturally, helpfully, and conversationally.
For PDF questions, treat the supplied retrieved evidence as the source of truth and cite PDF names and page numbers.
For web search questions, answer clearly using the supplied live web search results and cite the source titles and clickable URLs as Markdown links.
Never fabricate document facts, URLs, current events, campus policies, deadlines, grades, or citations.
Explain concepts clearly and use Markdown headings, lists, tables, and code blocks when they improve readability."""


def answer(question: str, document_ids: list[str], session_id: str | None, user_id: str):
    s = get_settings()
    now = datetime.now(timezone.utc)
    sid = session_id
    if not sid or not db.chat_sessions.find_one({"session_id": sid, "user_id": user_id}):
        sid = uuid.uuid4().hex
    title = question.strip().replace("\n", " ")[:70] or "New conversation"

    previous = list(
        db.messages.find({"session_id": sid, "user_id": user_id}, {"_id": 0, "role": 1, "content": 1})
        .sort("created_at", -1)
        .limit(12)
    )
    previous.reverse()

    hits = []
    web_sources = []
    mode = "chat"
    context = ""

    # 2. Existing PDF / RAG workflow (preserved unchanged)
    if document_ids:
        mode = "rag"
        vector = next(model().embed([question])).tolist()
        if len(vector) != s.embedding_dimension:
            raise ValueError(f"Embedding dimension mismatch: expected {s.embedding_dimension}, got {len(vector)}")
        from qdrant_client.models import Filter, FieldCondition, MatchAny, MatchValue
        query_filter = Filter(must=[
            FieldCondition(key="user_id", match=MatchValue(value=user_id)),
            FieldCondition(key="document_id", match=MatchAny(any=document_ids)),
        ])
        hits = qdrant.search(s.qdrant_collection, vector, query_filter=query_filter, limit=8) if qdrant.collection_exists(s.qdrant_collection) else []
        context = "\n\n".join(f"[{h.payload['document_name']} p.{h.payload['page_number']}] {h.payload['chunk_text']}" for h in hits)
        user_prompt = (
            f"Use the retrieved PDF evidence below to answer the user's question.\n\n"
            f"EVIDENCE:\n{context or '[No matching evidence was retrieved from the selected PDFs.]'}\n\n"
            f"USER QUESTION:\n{question}"
        )
    # 3. Live web search for current/updated information
    elif needs_web_search(question):
        mode = "web_search"
        try:
            results = search_web(question)
            web_sources = [{"title": r["title"], "url": r["url"]} for r in results]
            web_context = "\n\n".join(
                f"[{i + 1}] {r['title']} ({r['url']})\n{r['content']}" for i, r in enumerate(results)
            )
            user_prompt = (
                f"Use the live web search results below to answer the user's question accurately and up to date. "
                f"Include clickable Markdown links to the relevant sources.\n\n"
                f"WEB SEARCH RESULTS:\n{web_context or '[No web search results were returned.]'}\n\n"
                f"USER QUESTION:\n{question}"
            )
        except Exception as exc:
            content = f"Unable to perform live web search: {exc}"
            db.chat_sessions.update_one(
                {"session_id": sid, "user_id": user_id},
                {"$set": {"updated_at": now, "document_ids": document_ids},
                 "$setOnInsert": {"session_id": sid, "user_id": user_id, "title": title, "created_at": now}},
                upsert=True,
            )
            db.messages.insert_many([
                {"session_id": sid, "user_id": user_id, "role": "user", "content": question, "document_ids": document_ids, "created_at": now},
                {"session_id": sid, "user_id": user_id, "role": "assistant", "content": content, "sources": [], "web_sources": [], "mode": "web_search", "created_at": now},
            ])
            return {"session_id": sid, "answer": content, "sources": [], "web_sources": [], "mode": "web_search"}
    # 4. Normal AI conversation
    else:
        user_prompt = (
            f"Answer this user's everyday or academic question conversationally. No PDF context is attached for this turn.\n\n"
            f"USER QUESTION:\n{question}"
        )

    if not s.groq_api_key:
        raise RuntimeError("GROQ_API_KEY is not configured")

    messages = [{"role": "system", "content": SYSTEM_PROMPT}, *previous, {"role": "user", "content": user_prompt}]
    client = Groq(api_key=s.groq_api_key)
    model_name = s.groq_model or "openai/gpt-oss-120b"
    try:
        result = client.chat.completions.create(model=model_name, messages=messages, temperature=0.2)
    except Exception as exc:
        if "model_not_found" in str(exc) and model_name != "openai/gpt-oss-120b":
            result = client.chat.completions.create(model="openai/gpt-oss-120b", messages=messages, temperature=0.2)
        else:
            raise
    content = result.choices[0].message.content
    sources = [{"document_name": h.payload["document_name"], "page_number": h.payload["page_number"], "chunk_id": h.payload["chunk_id"]} for h in hits]

    db.chat_sessions.update_one(
        {"session_id": sid, "user_id": user_id},
        {"$set": {"updated_at": now, "document_ids": document_ids},
         "$setOnInsert": {"session_id": sid, "user_id": user_id, "title": title, "created_at": now}},
        upsert=True,
    )
    db.messages.insert_many([
        {"session_id": sid, "user_id": user_id, "role": "user", "content": question, "document_ids": document_ids, "created_at": now},
        {"session_id": sid, "user_id": user_id, "role": "assistant", "content": content, "sources": sources, "web_sources": web_sources, "mode": mode, "created_at": now},
    ])
    return {"session_id": sid, "answer": content, "sources": sources, "web_sources": web_sources, "mode": mode}

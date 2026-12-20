import base64, uuid, hashlib, secrets, re, logging, time
from datetime import datetime, timezone, timedelta
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from fastapi import FastAPI, HTTPException, Depends, Body, Header, Query, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from .core.config import get_settings
from .database import db, init_indexes, qdrant
from .schemas import (UploadInit, UploadChunk, UploadComplete, ChatRequest, RegisterRequest, LoginRequest,
    OtpRequest, ResendOtpRequest, ForgotPasswordRequest, ResetPasswordRequest,
    AdminCreateUserRequest, AdminUpdateUserRequest, clean_doc)
from .services.auth import (_hash_password, verify_password, create_token, get_current_user,
    require_admin, new_otp_challenge, verify_otp)
from .services.email import send_otp_email, send_welcome_email, send_login_notification_email
from .services.processor import process_document
from .services.rag import answer

app = FastAPI(title="CognitChat", version="1.0.0")
log = logging.getLogger(__name__)
s = get_settings()
_allowed_origins = list(dict.fromkeys([
    o.strip().rstrip("/")
    for o in (s.frontend_url, s.frontend_origin, "https://cognitchat.vercel.app", "http://localhost:5173", "http://127.0.0.1:5173")
    if o and o.strip()
]))
app.add_middleware(CORSMiddleware, allow_origins=_allowed_origins, allow_credentials=True, allow_methods=["*"], allow_headers=["*"])
pool = ThreadPoolExecutor(max_workers=2)

@app.on_event("startup")
def startup():
    init_indexes()
    if s.super_admin_email and s.super_admin_password:
        email = s.super_admin_email.strip().lower()
        if not db.users.find_one({'email': email}):
            db.users.insert_one({'user_id': uuid.uuid4().hex, 'name': 'Super Admin', 'email': email,
                'password_hash': _hash_password(s.super_admin_password), 'role': 'super_admin',
                'is_active': True, 'email_verified': True, 'created_at': datetime.now(timezone.utc)})
    for doc in db.documents.find({"status": {"$in": ["queued", "processing"]}}):
        pool.submit(process_document, doc["document_id"], doc["path"])

@app.get("/api/health")
def health(): return {"status": "ok", "service": "cognitchat"}

@app.get("/api/health/database")
def db_health():
    try: db.command("ping"); return {"status": "ok"}
    except Exception as e: raise HTTPException(503, str(e))

@app.get("/api/health/vector-db")
def vector_health():
    try: qdrant.get_collections(); return {"status": "ok", "backend": "qdrant-local"}
    except Exception as e: raise HTTPException(503, str(e))

@app.post("/api/auth/register")
def register(req: RegisterRequest):
    t0 = time.monotonic()
    email = req.email.strip().lower()
    phone = (req.phone or "").strip()
    username = req.username.strip().lower()
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        raise HTTPException(400, "Enter a valid email address")
    if phone and not re.fullmatch(r"\+?[0-9\s\-()]{7,20}", phone):
        raise HTTPException(400, "Enter a valid phone number")
    if not re.fullmatch(r"[a-z0-9_]{3,32}", username):
        raise HTTPException(400, "Username must be 3-32 characters (letters, numbers, underscores)")
    if not (re.search(r"[A-Za-z]", req.password) and re.search(r"\d", req.password)):
        raise HTTPException(400, "Password must contain at least one letter and one number")

    t_db = time.monotonic()
    if db.users.find_one({"email": email}):
        raise HTTPException(409, "An account with this email already exists")
    if phone and db.users.find_one({"phone": phone}):
        raise HTTPException(409, "An account with this phone number already exists")
    if db.users.find_one({"username": username}):
        raise HTTPException(409, "This username is already taken")
    log.info("register stage=mongo_lookup elapsed_ms=%.1f", (time.monotonic() - t_db) * 1000)

    t_hash = time.monotonic()
    pw_hash = _hash_password(req.password)
    log.info("register stage=password_hash elapsed_ms=%.1f", (time.monotonic() - t_hash) * 1000)

    t_otp = time.monotonic()
    challenge_id, otp = new_otp_challenge(
        email,
        'register',
        name=req.name.strip(),
        contact_email=email,
        phone=phone or None,
        username=username,
        password_hash=pw_hash,
    )
    log.info("register stage=otp_store elapsed_ms=%.1f", (time.monotonic() - t_otp) * 1000)

    t_mail = time.monotonic()
    try:
        send_otp_email(email, otp, 'register', name=req.name.strip())
    except Exception as exc:
        log.error("register stage=email_send failed elapsed_ms=%.1f err=%s", (time.monotonic() - t_mail) * 1000, exc)
        db.otp_challenges.delete_one({'challenge_id': challenge_id})
        raise HTTPException(503, str(exc))
    log.info("register stage=email_send elapsed_ms=%.1f total_ms=%.1f", (time.monotonic() - t_mail) * 1000, (time.monotonic() - t0) * 1000)
    return {"otp_required": True, "challenge_id": challenge_id, "message": "Verification code sent to your email"}

def _safe_send_email(fn, *args, **kwargs) -> None:
    try:
        fn(*args, **kwargs)
    except Exception:
        pass


@app.post("/api/auth/register/verify")
def verify_registration(req: OtpRequest, background_tasks: BackgroundTasks):
    item = verify_otp(req.challenge_id, req.otp, 'register')
    email = item.get('contact_email') or (item.get('email') if '@' in (item.get('email') or '') else None)
    phone = item.get('phone')
    username = item.get('username', '')
    if email and db.users.find_one({'email': email}):
        raise HTTPException(409, 'An account with this email already exists')
    if phone and db.users.find_one({'phone': phone}):
        raise HTTPException(409, 'An account with this phone number already exists')
    if username and db.users.find_one({'username': username}):
        raise HTTPException(409, 'This username is already taken')
    user_id = uuid.uuid4().hex
    user_doc = {
        'user_id': user_id,
        'name': item['name'],
        'username': username,
        'password_hash': item['password_hash'],
        'role': 'user',
        'is_active': True,
        'email_verified': True,
        'created_at': datetime.now(timezone.utc),
    }
    if email:
        user_doc['email'] = email
    if phone:
        user_doc['phone'] = phone
    db.users.insert_one(user_doc)
    db.otp_challenges.delete_one({'_id': item['_id']})
    if email:
        background_tasks.add_task(_safe_send_email, send_welcome_email, email, item['name'])
    return {"token": create_token(user_id), "user": {"user_id": user_id, "name": item['name'], "email": email or '', "phone": phone or '', "username": username, "role": 'user'}, "message": "Registration successful"}

@app.post("/api/auth/otp/resend")
def resend_otp(req: ResendOtpRequest):
    item = db.otp_challenges.find_one({'challenge_id': req.challenge_id})
    if not item:
        raise HTTPException(400, 'OTP challenge is invalid or expired')
    resend_available_at = item['resend_available_at']
    if resend_available_at.tzinfo is None:
        resend_available_at = resend_available_at.replace(tzinfo=timezone.utc)
    if resend_available_at > datetime.now(timezone.utc):
        raise HTTPException(429, 'Please wait before requesting another OTP')
    extra = {k: v for k, v in item.items() if k in {'name', 'contact_email', 'phone', 'username', 'password_hash'}}
    challenge_id, otp = new_otp_challenge(item['email'], item['purpose'], **extra)
    try:
        resend_name = item.get('name') or (db.users.find_one({'email': item['email']}) or {}).get('name')
        send_otp_email(item['email'], otp, item['purpose'], name=resend_name, is_resend=True)
    except Exception as exc:
        db.otp_challenges.delete_one({'challenge_id': challenge_id})
        raise HTTPException(503, str(exc))
    return {"challenge_id": challenge_id, "message": "A new verification code was sent"}

@app.post("/api/auth/login")
def login(req: LoginRequest, background_tasks: BackgroundTasks):
    user = db.users.find_one({"email": req.email.strip().lower()})
    if not user or not verify_password(req.password, user.get("password_hash", "")): raise HTTPException(401, "Invalid email or password")
    if user.get('is_active', True) is False: raise HTTPException(403, 'This account is restricted')
    if user.get('email'):
        ist = timezone(timedelta(hours=5, minutes=30))
        login_time = datetime.now(ist).strftime("%Y-%m-%d %I:%M:%S %p IST")
        background_tasks.add_task(
            _safe_send_email,
            send_login_notification_email,
            user['email'],
            user.get('name'),
            user.get('username') or user['email'],
            login_time,
        )
    return {"token": create_token(user["user_id"]), "user": {"user_id": user["user_id"], "name": user["name"], "email": user["email"], "role": user.get('role', 'user')}}

@app.post("/api/auth/password/forgot")
def forgot_password(req: ForgotPasswordRequest):
    email = (req.email or req.identifier or "").strip().lower()
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        raise HTTPException(400, "Enter a valid email address")
    user = db.users.find_one({'email': email})
    if not user:
        return {"message": "If that email is registered, a verification code has been sent"}
    challenge_id, otp = new_otp_challenge(email, 'forgot')
    try:
        send_otp_email(email, otp, 'forgot', name=user.get('name'))
    except Exception as exc:
        db.otp_challenges.delete_one({'challenge_id': challenge_id})
        raise HTTPException(503, str(exc))
    return {"challenge_id": challenge_id, "message": "If that email is registered, a verification code has been sent"}

@app.post("/api/auth/password/forgot/verify")
def verify_forgot_password(req: OtpRequest):
    item = verify_otp(req.challenge_id, req.otp, 'forgot')
    target = db.users.find_one({'email': item['email']})
    if not target:
        raise HTTPException(400, 'Password reset authorization is invalid')
    reset_token = secrets.token_urlsafe(32)
    db.reset_tokens.insert_one({'token_hash': hashlib.sha256(reset_token.encode()).hexdigest(),
        'user_id': target['user_id'],
        'expires_at': datetime.now(timezone.utc) + timedelta(minutes=10)})
    db.otp_challenges.delete_one({'_id': item['_id']})
    return {"reset_token": reset_token}

@app.post("/api/auth/password/reset")
def reset_password(req: ResetPasswordRequest):
    token_hash = hashlib.sha256(req.reset_token.encode()).hexdigest()
    item = db.reset_tokens.find_one({'token_hash': token_hash, 'expires_at': {'$gt': datetime.now(timezone.utc)}})
    if not item: raise HTTPException(400, 'Password reset authorization is invalid or expired')
    result = db.users.update_one({'user_id': item['user_id']}, {'$set': {'password_hash': _hash_password(req.password)}})
    if not result.matched_count: raise HTTPException(400, 'User account not found')
    db.auth_sessions.delete_many({'user_id': item['user_id']})
    db.reset_tokens.delete_one({'_id': item['_id']})
    return {"message": "Password reset successful"}

@app.get("/api/auth/me")
def me(user: dict = Depends(get_current_user)): return user

@app.post("/api/auth/logout")
def logout(authorization: str | None = Header(default=None), user: dict = Depends(get_current_user)):
    import hashlib
    token = authorization.split(" ", 1)[1].strip()
    db.auth_sessions.delete_one({"token_hash": hashlib.sha256(token.encode()).hexdigest(), "user_id": user["user_id"]})
    return {"logged_out": True}

@app.get("/api/admin/users")
def admin_users(search: str = Query(default="", max_length=120), status: str = Query(default="all"),
                page: int = Query(default=1, ge=1), page_size: int = Query(default=10, ge=1, le=100),
                user: dict = Depends(require_admin)):
    if status not in {'all', 'active', 'restricted'}:
        raise HTTPException(400, 'Invalid account status filter')
    query = {}
    clauses = []
    if search.strip():
        escaped = re.escape(search.strip())
        clauses.append({'$or': [{'name': {'$regex': escaped, '$options': 'i'}}, {'email': {'$regex': escaped, '$options': 'i'}}]})
    if status == 'active': clauses.append({'$or': [{'is_active': True}, {'is_active': {'$exists': False}}]})
    if status == 'restricted': query['is_active'] = False
    if clauses: query['$and'] = clauses
    total = db.users.count_documents(query)
    items = list(db.users.find(query, {'password_hash': 0}).sort('created_at', -1).skip((page - 1) * page_size).limit(page_size))
    return {'users': [clean_doc(item) for item in items], 'total': total, 'page': page, 'page_size': page_size,
        'total_pages': max(1, (total + page_size - 1) // page_size)}

@app.get("/api/admin/dashboard")
def admin_dashboard(user: dict = Depends(require_admin)):
    total = db.users.count_documents({})
    restricted = db.users.count_documents({'is_active': False})
    recent = list(db.users.find({}, {'password_hash': 0}).sort('created_at', -1).limit(5))
    return {'total_users': total, 'active_users': total - restricted, 'restricted_users': restricted,
        'recent_users': [clean_doc(item) for item in recent]}

@app.post("/api/admin/users")
def admin_create_user(req: AdminCreateUserRequest, admin: dict = Depends(require_admin)):
    email = req.email.strip().lower()
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email): raise HTTPException(400, 'Enter a valid email address')
    if req.role not in {'user', 'super_admin'}: raise HTTPException(400, 'Invalid role')
    if db.users.find_one({'email': email}): raise HTTPException(409, 'An account with this email already exists')
    user_id = uuid.uuid4().hex
    db.users.insert_one({'user_id': user_id, 'name': req.name.strip(), 'email': email,
        'password_hash': _hash_password(req.password), 'role': req.role, 'is_active': req.is_active,
        'email_verified': True, 'created_at': datetime.now(timezone.utc)})
    return {'user_id': user_id, 'name': req.name.strip(), 'email': email, 'role': req.role, 'is_active': req.is_active}

@app.patch("/api/admin/users/{user_id}")
def admin_update_user(user_id: str, req: AdminUpdateUserRequest, admin: dict = Depends(require_admin)):
    changes = req.model_dump(exclude_unset=True)
    if user_id == admin['user_id'] and changes.get('is_active') is False:
        raise HTTPException(400, 'You cannot restrict your own account')
    if user_id == admin['user_id'] and changes.get('role') == 'user':
        raise HTTPException(400, 'You cannot remove your own Super Admin role')
    if 'email' in changes:
        changes['email'] = changes['email'].strip().lower()
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", changes['email']): raise HTTPException(400, 'Enter a valid email address')
        if db.users.find_one({'email': changes['email'], 'user_id': {'$ne': user_id}}):
            raise HTTPException(409, 'An account with this email already exists')
    if 'role' in changes and changes['role'] not in {'user', 'super_admin'}: raise HTTPException(400, 'Invalid role')
    if not changes: raise HTTPException(400, 'No changes supplied')
    result = db.users.update_one({'user_id': user_id}, {'$set': changes})
    if not result.matched_count: raise HTTPException(404, 'User not found')
    return {'updated': True}

@app.post("/api/admin/users/{user_id}/restrict")
def admin_restrict_user(user_id: str, admin: dict = Depends(require_admin)):
    if user_id == admin['user_id']: raise HTTPException(400, 'You cannot restrict your own account')
    result = db.users.update_one({'user_id': user_id}, {'$set': {'is_active': False}})
    if not result.matched_count: raise HTTPException(404, 'User not found')
    db.auth_sessions.delete_many({'user_id': user_id})
    return {'is_active': False}

@app.post("/api/admin/users/{user_id}/reactivate")
def admin_reactivate_user(user_id: str, admin: dict = Depends(require_admin)):
    result = db.users.update_one({'user_id': user_id}, {'$set': {'is_active': True}})
    if not result.matched_count: raise HTTPException(404, 'User not found')
    return {'is_active': True}

@app.post("/api/documents/upload/init")
def upload_init(req: UploadInit, user: dict = Depends(get_current_user)):
    if not req.filename.lower().endswith(".pdf"): raise HTTPException(400, "Only PDF files are accepted")
    if req.size > s.max_upload_size: raise HTTPException(413, "File exceeds configured upload limit")
    uid = uuid.uuid4().hex; temp = s.storage_dir / "temporary" / f"{uid}.part"; temp.touch()
    db.uploads.insert_one({"upload_id": uid, "user_id": user["user_id"], "filename": Path(req.filename).name, "size": req.size, "file_hash": req.file_hash, "temp_path": str(temp), "received": 0, "created_at": datetime.now(timezone.utc)})
    return {"upload_id": uid, "chunk_size": s.upload_chunk_size}

@app.put("/api/documents/upload/chunk")
def upload_chunk(req: UploadChunk, user: dict = Depends(get_current_user)):
    item = db.uploads.find_one({"upload_id": req.upload_id})
    if not item or item.get("user_id") != user["user_id"]: raise HTTPException(404, "Unknown upload")
    if not req.data: raise HTTPException(400, "Chunk data is required")
    try: raw = base64.b64decode(req.data, validate=True)
    except Exception: raise HTTPException(400, "Chunk must be base64")
    if req.offset != item["received"]: raise HTTPException(409, f"Expected offset {item['received']}")
    if item["received"] + len(raw) > item["size"]: raise HTTPException(413, "Upload exceeds declared size")
    with open(item["temp_path"], "ab") as f: f.write(raw)
    received = item["received"] + len(raw); db.uploads.update_one({"upload_id": req.upload_id}, {"$set": {"received": received}})
    return {"received": received, "complete": received == item["size"]}

@app.post("/api/documents/upload/complete")
def upload_complete(req: UploadComplete, user: dict = Depends(get_current_user)):
    item = db.uploads.find_one({"upload_id": req.upload_id})
    if not item or item.get("user_id") != user["user_id"]: raise HTTPException(404, "Unknown upload")
    if item["received"] != item["size"]: raise HTTPException(409, "Upload is incomplete")
    with open(item["temp_path"], "rb") as f: magic = f.read(5)
    if magic != b"%PDF-": raise HTTPException(400, "Invalid PDF file")
    did = uuid.uuid4().hex; final = s.storage_dir / "uploads" / f"{did}.pdf"; Path(item["temp_path"]).replace(final)
    doc = {"document_id": did, "upload_id": req.upload_id, "user_id": user["user_id"], "filename": item["filename"], "size": item["size"], "path": str(final), "status": "queued", "created_at": datetime.now(timezone.utc)}
    db.documents.insert_one(doc); pool.submit(process_document, did, str(final)); return {"document_id": did, "status": "queued"}

@app.get("/api/documents")
def documents(user: dict = Depends(get_current_user)): return [clean_doc(x) for x in db.documents.find({"user_id": user["user_id"]}, {"path": 0}).sort("created_at", -1)]

@app.get("/api/documents/{document_id}/status")
def document_status(document_id: str, user: dict = Depends(get_current_user)):
    d = db.documents.find_one({"document_id": document_id, "user_id": user["user_id"]}, {"path": 0})
    if not d: raise HTTPException(404, "Document not found")
    return clean_doc(d)

@app.delete("/api/documents/{document_id}")
def delete_document(document_id: str, user: dict = Depends(get_current_user)):
    d = db.documents.find_one({"document_id": document_id, "user_id": user["user_id"]})
    if not d: raise HTTPException(404, "Document not found")
    try:
        from qdrant_client.models import Filter, FieldCondition, MatchValue
        qdrant.delete(s.qdrant_collection, Filter(must=[FieldCondition(key="document_id", match=MatchValue(value=document_id))]))
    except Exception: pass
    Path(d["path"]).unlink(missing_ok=True); db.documents.delete_one({"document_id": document_id}); return {"deleted": True}

@app.post("/api/chat")
def chat(req: ChatRequest, user: dict = Depends(get_current_user)):
    try: return answer(req.question, req.document_ids, req.session_id, user["user_id"])
    except Exception as e: raise HTTPException(502, str(e))

@app.get("/api/chat/sessions")
def sessions(user: dict = Depends(get_current_user)): return [clean_doc(x) for x in db.chat_sessions.find({"user_id": user["user_id"]}, {"_id": 0}).sort("updated_at", -1)]

@app.get("/api/chat/sessions/{session_id}")
def session(session_id: str, user: dict = Depends(get_current_user)): return {"session_id": session_id, "messages": list(db.messages.find({"session_id": session_id, "user_id": user["user_id"]}, {"_id": 0}).sort("created_at", 1))}

@app.delete("/api/chat/sessions/{session_id}")
def delete_session(session_id: str, user: dict = Depends(get_current_user)): db.chat_sessions.delete_one({"session_id": session_id, "user_id": user["user_id"]}); db.messages.delete_many({"session_id": session_id, "user_id": user["user_id"]}); return {"deleted": True}

@app.patch("/api/chat/sessions/{session_id}")
def rename_session(session_id: str, payload: dict = Body(...), user: dict = Depends(get_current_user)):
    title = str(payload.get("title", "")).strip()[:100]
    if not title: raise HTTPException(400, "Title is required")
    result = db.chat_sessions.update_one({"session_id": session_id, "user_id": user["user_id"]}, {"$set": {"title": title}})
    if not result.matched_count: raise HTTPException(404, "Conversation not found")
    return {"session_id": session_id, "title": title}

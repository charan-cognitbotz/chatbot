import hashlib
import hmac
import secrets
from datetime import datetime, timezone, timedelta
from fastapi import Header, HTTPException, Depends
from ..database import db
from ..core.config import get_settings

def _hash_password(password: str, salt: bytes | None = None) -> str:
    salt = salt or secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac('sha256', password.encode(), salt, 240_000)
    return f'{salt.hex()}:{digest.hex()}'

def verify_password(password: str, stored: str) -> bool:
    try:
        salt_hex, digest_hex = stored.split(':', 1)
        expected = hashlib.pbkdf2_hmac('sha256', password.encode(), bytes.fromhex(salt_hex), 240_000).hex()
        return hmac.compare_digest(expected, digest_hex)
    except ValueError:
        return False

def create_token(user_id: str) -> str:
    token = secrets.token_urlsafe(32)
    db.auth_sessions.insert_one({'token_hash': hashlib.sha256(token.encode()).hexdigest(), 'user_id': user_id, 'created_at': datetime.now(timezone.utc), 'expires_at': datetime.now(timezone.utc) + timedelta(days=7)})
    return token

def get_current_user(authorization: str | None = Header(default=None)) -> dict:
    if not authorization or not authorization.lower().startswith('bearer '):
        raise HTTPException(401, 'Login required')
    token_hash = hashlib.sha256(authorization.split(' ', 1)[1].strip().encode()).hexdigest()
    session = db.auth_sessions.find_one({'token_hash': token_hash, 'expires_at': {'$gt': datetime.now(timezone.utc)}})
    if not session:
        raise HTTPException(401, 'Invalid or expired login session')
    user = db.users.find_one({'user_id': session['user_id']}, {'_id': 0, 'password_hash': 0})
    if not user:
        raise HTTPException(401, 'User account not found')
    if user.get('is_active', True) is False:
        raise HTTPException(403, 'This account is restricted')
    user.setdefault('role', 'user')
    return user

def require_admin(user: dict = Depends(get_current_user)) -> dict:
    if user.get('role') != 'super_admin':
        raise HTTPException(403, 'Super Admin access required')
    return user

def new_otp() -> str:
    return f'{secrets.randbelow(1_000_000):06d}'

def otp_hash(otp: str) -> str:
    return hashlib.sha256(otp.encode()).hexdigest()

def new_otp_challenge(email: str, purpose: str, **extra) -> tuple[str, str]:
    s = get_settings()
    challenge_id = secrets.token_urlsafe(32)
    otp = new_otp()
    now = datetime.now(timezone.utc)
    db.otp_challenges.delete_many({'email': email, 'purpose': purpose})
    db.otp_challenges.insert_one({
        'challenge_id': challenge_id, 'email': email, 'purpose': purpose,
        'otp_hash': otp_hash(otp), 'attempts': 0,
        'created_at': now, 'expires_at': now + timedelta(minutes=s.otp_expiry_minutes),
        'resend_available_at': now + timedelta(seconds=s.otp_resend_cooldown_seconds), **extra,
    })
    return challenge_id, otp

def verify_otp(challenge_id: str, otp: str, purpose: str) -> dict:
    s = get_settings()
    item = db.otp_challenges.find_one({'challenge_id': challenge_id, 'purpose': purpose})
    now = datetime.now(timezone.utc)
    if item and item['expires_at'].tzinfo is None:
        item['expires_at'] = item['expires_at'].replace(tzinfo=timezone.utc)
    if not item or item['expires_at'] <= now:
        raise HTTPException(400, 'OTP is expired or invalid')
    if item.get('attempts', 0) >= s.otp_max_attempts:
        raise HTTPException(429, 'Too many incorrect OTP attempts')
    if not hmac.compare_digest(item['otp_hash'], otp_hash(otp)):
        db.otp_challenges.update_one({'_id': item['_id']}, {'$inc': {'attempts': 1}})
        raise HTTPException(400, 'Incorrect OTP')
    return item

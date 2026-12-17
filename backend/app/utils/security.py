from datetime import datetime, timedelta, timezone
from uuid import uuid4
import bcrypt
import jwt
from app.core.config import settings

def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()

def verify_password(password: str, hashed_password: str) -> bool:
    try: return bcrypt.checkpw(password.encode(), hashed_password.encode())
    except ValueError: return False

def create_token(subject: str, expires_delta: timedelta, token_type: str) -> str:
    payload = {"sub": subject, "type": token_type, "jti": str(uuid4()), "exp": datetime.now(timezone.utc) + expires_delta}
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)

def create_access_token(user_id: int) -> str:
    return create_token(str(user_id), timedelta(minutes=settings.access_token_expire_minutes), "access")

def create_refresh_token(user_id: int) -> tuple[str, datetime]:
    expires_at = datetime.now(timezone.utc) + timedelta(days=settings.refresh_token_expire_days)
    return create_token(str(user_id), timedelta(days=settings.refresh_token_expire_days), "refresh"), expires_at

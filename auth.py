import os
from datetime import datetime, timedelta
from jose import jwt, JWTError
from passlib.context import CryptContext
from fastapi import HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

SECRET = "change_this_to_a_long_random_string_later"
ALGO = "HS256"
pwd = CryptContext(schemes=["bcrypt"], deprecated="auto")
bearer = HTTPBearer()

# In-memory user store (for demo; swap for a real DB later)
USERS = {}


def hash_password(p):
    return pwd.hash(p)


def verify_password(p, h):
    return pwd.verify(p, h)


def create_token(username, tenant_id):
    payload = {
        "sub": username,
        "tenant": tenant_id,
        "exp": datetime.utcnow() + timedelta(hours=24),
    }
    return jwt.encode(payload, SECRET, algorithm=ALGO)


def get_current_user(creds: HTTPAuthorizationCredentials = Depends(bearer)):
    try:
        data = jwt.decode(creds.credentials, SECRET, algorithms=[ALGO])
        return {"username": data["sub"], "tenant": data["tenant"]}
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
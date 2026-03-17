from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials
from jose import jwt, JWTError
from datetime import datetime

from app.auth.security import security
from app.config.settings import SECRET_KEY, ALGORITHM
from app.database.mongodb import users, refresh_tokens

def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security)
):
    token = credentials.credentials
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        email = payload.get("sub")
        if email is None:
            raise HTTPException(status_code=401, detail="Invalid token")
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid or expired token")

    user = users.find_one({"email": email})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    # 🔴 NEW CHECK
    session = refresh_tokens.find_one({"email": email})
    if not session:
        raise HTTPException(
            status_code=401,
            detail="Session expired. Please login again."
        )
        
    # ✅ TIME EXPIRY CHECK
    if datetime.utcnow() > session["expires_at"]:
        # expired session remove bhi kar do
        refresh_tokens.delete_many({"email": email})
        raise HTTPException(
            status_code=401,
            detail="Session expired. Please login again."
        )

    return user

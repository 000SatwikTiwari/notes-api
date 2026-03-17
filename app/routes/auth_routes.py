from fastapi import APIRouter, Depends, HTTPException
from datetime import datetime, timedelta
from jose import jwt, JWTError

from app.models.schemas import (
    Register, VerifyOTP, ResendOTP, Login, 
    ChangePassword, ForgotPassword, RefreshTokenRequest
)
from app.auth.password import hash_password, verify_password, validate_password
from app.auth.jwt_handler import create_access_token, create_refresh_token
from app.database.mongodb import users, pending, refresh_tokens, notes
from app.utils.otp import generate_otp
from app.utils.email_service import send_otp_email
from app.dependencies.get_current_user import get_current_user
from app.config.settings import SECRET_KEY, ALGORITHM, REFRESH_TOKEN_EXPIRE_DAYS

router = APIRouter()

@router.post("/register")
def register(user: Register):
    validate_password(user.password)

    if users.find_one({"email": user.email}):
        raise HTTPException(status_code=400, detail="Email already exists")

    otp = generate_otp()
    send_otp_email(user.email, otp)

    pending.insert_one({
        "email": user.email,
        "password": hash_password(user.password),
        "otp": otp,
        "otp_expiry": datetime.utcnow() + timedelta(minutes=5),
        "type": "register"  ## ye islie store kar rhe hain taki 
                            ## pending table me agar registration
                            # ka hai to wo vierify krke pura add kre
                            # or agar padd word change krna h to wo kre 
    })

    return {"msg": "OTP sent to email"}


@router.post("/verify-otp")
def verify_otp(data: VerifyOTP):
    user = pending.find_one({"email": data.email})

    if not user:
        raise HTTPException(status_code=404, detail="Request not found")

    if datetime.utcnow() > user["otp_expiry"]:
        raise HTTPException(
            status_code=400,
            detail="OTP expired. Please resend OTP"
        )

    if user["otp"] != data.otp:
        raise HTTPException(status_code=400, detail="Invalid OTP")

    # -------- REGISTER FLOW --------
    if user["type"] == "register":
        users.insert_one({
            "email": user["email"],
            "password": user["password"]
        })
        pending.delete_one({"_id": user["_id"]})
        return {"msg": "User registered successfully"}

    # -------- FORGOT PASSWORD FLOW --------
    elif user["type"] == "forgot_password":
        users.update_one(
            {"email": user["email"]},
            {"$set": {"password": user["new_password"]}}
        )
        pending.delete_one({"_id": user["_id"]})
        return {
            "msg": "Password changed successfully. You can login now."
        }


@router.post("/resend-otp")
def resend_otp(data: ResendOTP):
    user = pending.find_one({"email": data.email})

    if not user:
        raise HTTPException(status_code=404, detail="Request not found")

    otp = generate_otp()
    send_otp_email(data.email, otp)

    pending.update_one(
        {"email": data.email},
        {
            "$set": {
                "otp": otp,
                "otp_expiry": datetime.utcnow() + timedelta(minutes=5)
            }
        }
    )

    return {"msg": "New OTP sent to email"}


@router.post("/login")
def login(user: Login):
    db_user = users.find_one({"email": user.email})

    if not db_user:
        raise HTTPException(status_code=404, detail="User not found")

    if not verify_password(user.password, db_user["password"]):
        raise HTTPException(status_code=401, detail="Wrong password")

    access_token = create_access_token({"sub": user.email})
    refresh_token = create_refresh_token({"sub": user.email})

    refresh_tokens.insert_one({
        "email": user.email,
        "token": refresh_token,
        "created_at": datetime.utcnow(),
        "expires_at": datetime.utcnow() + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS)
    })

    return {
        "msg": "Login success",
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer"
    }


@router.post("/change-password")
def change_password(data: ChangePassword, user=Depends(get_current_user)):
    if not verify_password(data.old_password, user["password"]):
        raise HTTPException(
            status_code=400,
            detail="Wrong old password, retry!"
        )

    users.update_one(
        {"email": user["email"]},
        {"$set": {"password": hash_password(data.new_password)}}
    )
    return {"msg": "Password changed successfully"}


@router.post("/forgot-password")
def forgot_password(data: ForgotPassword):
    user = users.find_one({"email": data.email})
    validate_password(data.new_password)
    
    if not user:
        raise HTTPException(status_code=404, detail="User not registered")

    otp = generate_otp()
    send_otp_email(data.email, otp)

    pending.insert_one({
        "email": data.email,
        "new_password": hash_password(data.new_password),
        "otp": otp,
        "otp_expiry": datetime.utcnow() + timedelta(minutes=5),
        "type": "forgot_password"
    })

    return {"msg": "OTP sent for password reset"}


@router.post("/refresh-token")
def refresh_token(data: RefreshTokenRequest):
    try:
        payload = jwt.decode(
            data.refresh_token,
            SECRET_KEY,
            algorithms=[ALGORITHM]
        )
        email = payload.get("sub")
        if email is None:
            raise HTTPException(status_code=401, detail="Invalid token")

    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid refresh token")

    stored = refresh_tokens.find_one({
        "email": email,
        "token": data.refresh_token
    })

    if not stored:
        raise HTTPException(status_code=401, detail="Token not recognized")

    new_access_token = create_access_token({"sub": email})

    return {
        "access_token": new_access_token,
        "token_type": "bearer"
    }


@router.delete("/delete-account")
def delete_account(user=Depends(get_current_user)):
    users.delete_one({"email": user["email"]})
    notes.delete_many({"email": user["email"]})
    refresh_tokens.delete_many({"email": user["email"]})
    return {"msg": "Account deleted successfully"}


@router.post("/logout")
def logout(user=Depends(get_current_user)):
    refresh_tokens.delete_many({"email": user["email"]})
    return {
        "msg": "Logout successful"
    }

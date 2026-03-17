from pydantic import BaseModel

class Register(BaseModel):
    email: str
    password: str

class Login(BaseModel):
    email: str
    password: str

class VerifyOTP(BaseModel):
    email: str
    otp: str

class ResendOTP(BaseModel):
    email: str

class RefreshTokenRequest(BaseModel):
    refresh_token: str

class ChangePassword(BaseModel):
    old_password: str
    new_password: str

class ForgotPassword(BaseModel):
    email: str
    new_password: str

class NoteCreate(BaseModel):
    title: str
    content: str

class NoteSearch(BaseModel):
    title: str

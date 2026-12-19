from datetime import datetime
from pydantic import BaseModel, EmailStr, ConfigDict

class RegisterRequest(BaseModel):
    email: EmailStr
    password: str
    name: str | None = None

class LoginRequest(BaseModel):
    email: EmailStr
    password: str

class UserOut(BaseModel):
    id: int
    email: str
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)

class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"

class HistoryItem(BaseModel):
    id: int
    original_filename: str
    status: str
    summary: str
    tags: list[str]
    created_at: datetime

class JobDetail(HistoryItem):
    transcript: str
    corrected_text: str
    questions: list[str]
    error_message: str | None = None

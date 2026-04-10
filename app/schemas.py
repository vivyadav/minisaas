from datetime import datetime
from pydantic import BaseModel, EmailStr


# --- Auth ---
class SignupRequest(BaseModel):
    name: str
    email: EmailStr
    password: str

class LoginRequest(BaseModel):
    email: EmailStr
    password: str

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


# --- User ---
class UserCreate(BaseModel):
    name: str
    email: EmailStr
    password: str

class UserResponse(BaseModel):
    id: str
    name: str
    email: str
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


# --- API Key ---
class ApiKeyResponse(BaseModel):
    id: str
    key: str
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


# --- Usage ---
class UsageLogResponse(BaseModel):
    id: str
    user_id: str
    endpoint: str
    method: str
    timestamp: datetime

    model_config = {"from_attributes": True}


# --- Q&A ---
class QuestionRequest(BaseModel):
    question: str

class AnswerResponse(BaseModel):
    question: str
    answer: str
    context: str
    confidence: float

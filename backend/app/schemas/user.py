"""
Pydantic schemas for User-related API requests and responses.
"""
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, EmailStr, Field

from app.models.user import UserRole


# ── Requests ──────────────────────────────────────────────────────────────────

class UserCreate(BaseModel):
    full_name:    str = Field(..., min_length=2, max_length=100)
    email:        EmailStr
    password:     str = Field(..., min_length=8)
    phone_number: Optional[str] = None


class UserLogin(BaseModel):
    email:    EmailStr
    password: str


class UserRoleUpdate(BaseModel):
    role: UserRole


# ── Responses ─────────────────────────────────────────────────────────────────

class UserOut(BaseModel):
    id:             str
    full_name:      str
    email:          EmailStr
    phone_number:   Optional[str] = None
    role:           UserRole
    wallet_address: Optional[str] = None
    is_active:      bool
    created_at:     datetime

    model_config = {"from_attributes": True}


class Token(BaseModel):
    access_token: str
    token_type:   str = "bearer"
    user:         UserOut

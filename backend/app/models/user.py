"""
User Beanie document — stored in MongoDB collection ``users``.
"""
from datetime import datetime, timezone
from enum import Enum
from typing import Optional

from beanie import Document, Indexed
from pydantic import EmailStr, Field


class UserRole(str, Enum):
    citizen    = "citizen"
    government = "government"
    bank       = "bank"
    auditor    = "auditor"
    admin      = "admin"


class User(Document):
    full_name:       str
    email:           Indexed(EmailStr, unique=True)   # type: ignore[valid-type]
    hashed_password: str
    phone_number:    Optional[str] = None             # Twilio SMS number (optional, e.g. +1234567890)
    role:            UserRole   = UserRole.citizen
    wallet_address:  Optional[str] = None             # MetaMask address (optional)
    is_active:       bool       = True
    created_at:      datetime   = Field(default_factory=lambda: datetime.now(timezone.utc))

    class Settings:
        name = "users"
        indexes = ["email"]

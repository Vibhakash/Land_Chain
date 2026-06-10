"""
Application configuration — loads all settings from backend/.env
"""
import os
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # ── Database ────────────────────────────────────────────────────
    MONGODB_URL: str = ""

    # ── Security ────────────────────────────────────────────────────
    SECRET_KEY: str = "changeme"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440

    # ── Email ───────────────────────────────────────────────────────
    EMAIL_HOST: str = "smtp.gmail.com"
    EMAIL_PORT: int = 587
    EMAIL_USER: str = ""
    EMAIL_PASSWORD: str = ""

    # ── Pinata IPFS ─────────────────────────────────────────────────
    PINATA_API_KEY: str = ""
    PINATA_SECRET_API_KEY: str = ""

    # ── Twilio SMS ──────────────────────────────────────────────────
    TWILIO_ACCOUNT_SID: str = ""
    TWILIO_AUTH_TOKEN: str = ""
    TWILIO_PHONE_NUMBER: str = ""

    # ── Blockchain / Polygon Amoy ────────────────────────────────────
    ALCHEMY_URL: str = ""
    ADMIN_PRIVATE_KEY: str = ""
    MOCK_BLOCKCHAIN: bool = False

    # Deployed contract addresses (fill in after running deploy.js)
    REGISTER_CONTRACT_ADDRESS: str = ""
    TRANSFER_CONTRACT_ADDRESS: str = ""
    DISPUTE_CONTRACT_ADDRESS: str = ""
    CERTIFICATE_CONTRACT_ADDRESS: str = ""

    model_config = SettingsConfigDict(
        env_file=os.path.join(os.path.dirname(__file__), "..", "..", ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache()
def get_settings() -> Settings:
    return Settings()


settings = get_settings()

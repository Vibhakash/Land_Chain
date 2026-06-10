"""
MongoDB connection initialisation using Motor + Beanie ODM.
Call ``init_db()`` once at FastAPI startup.
"""
from beanie import init_beanie
from motor.motor_asyncio import AsyncIOMotorClient

from app.core.config import settings

_client: AsyncIOMotorClient | None = None


async def init_db() -> None:
    """Connect to MongoDB Atlas and initialise Beanie with all document models."""
    global _client

    # Lazy import to avoid circular dependencies at module load time
    from app.models.user import User
    from app.models.land import LandRecord
    from app.models.actions import (
        TransferRecord,
        DisputeRecord,
        Notification,
        AuditLog,
    )
    from app.api.routes.loans import LoanRecord

    _client = AsyncIOMotorClient(settings.MONGODB_URL)

    # Extract DB name from the URL (the path segment before '?')
    db_name = settings.MONGODB_URL.split("/")[-1].split("?")[0] or "land_registry"

    await init_beanie(
        database=_client[db_name],
        document_models=[
            User,
            LandRecord,
            TransferRecord,
            DisputeRecord,
            Notification,
            AuditLog,
            LoanRecord,
        ],
    )


async def close_db() -> None:
    """Close the Motor client on shutdown."""
    if _client is not None:
        _client.close()

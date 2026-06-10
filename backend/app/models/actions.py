"""
Supporting Beanie documents: TransferRecord, DisputeRecord, Notification, AuditLog.
"""
from datetime import datetime, timezone
from enum import Enum
from typing import Optional

from beanie import Document
from pydantic import Field


# ── Transfer ─────────────────────────────────────────────────────────────────

class TransferStatus(str, Enum):
    INITIATED    = "INITIATED"
    BUYER_LOCKED = "BUYER_LOCKED"
    GOV_APPROVED = "GOV_APPROVED"
    COMPLETED    = "COMPLETED"
    CANCELLED    = "CANCELLED"


class TransferRecord(Document):
    on_chain_transfer_id: Optional[int] = None   # ID from LandTransfer contract
    token_id:     int
    from_wallet:  str
    to_wallet:    str
    price_wei:    str = "0"                       # stored as string to avoid int overflow
    status:       TransferStatus = TransferStatus.INITIATED
    initiated_by: Optional[str] = None            # User._id
    tx_hash:      Optional[str] = None
    initiated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at:   datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    class Settings:
        name = "transfer_records"
        indexes = ["token_id", "from_wallet", "to_wallet", "status"]


# ── Dispute ──────────────────────────────────────────────────────────────────

class DisputeStatus(str, Enum):
    OPEN              = "OPEN"
    RESOLVED_FOR      = "RESOLVED_FOR"
    RESOLVED_AGAINST  = "RESOLVED_AGAINST"


class DisputeRecord(Document):
    on_chain_dispute_id: Optional[int] = None    # ID from LandDispute contract
    token_id:        int
    raised_by_wallet: str
    description:     str
    evidence_ipfs_cid: str = ""
    status:          DisputeStatus = DisputeStatus.OPEN
    tx_hash:         Optional[str] = None
    raised_at:       datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    resolved_at:     Optional[datetime] = None

    class Settings:
        name = "dispute_records"
        indexes = ["token_id", "status"]


# ── Notification ─────────────────────────────────────────────────────────────

class Notification(Document):
    user_id:    str                              # User._id (as string)
    title:      str
    message:    str
    notif_type: str = "info"                     # "approval" | "rejection" | "transfer" | "dispute" | "info"
    is_read:    bool = False
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    class Settings:
        name = "notifications"
        indexes = ["user_id", "is_read"]


# ── AuditLog ─────────────────────────────────────────────────────────────────

class AuditLog(Document):
    actor_id:     Optional[str] = None           # User._id of whoever performed the action
    actor_wallet: Optional[str] = None
    action:       str                            # e.g. "APPROVE_LAND", "REJECT_LAND"
    target_id:    Optional[str] = None           # token_id or record _id
    target_type:  str = ""                       # "LAND" | "TRANSFER" | "DISPUTE"
    tx_hash:      Optional[str] = None
    notes:        Optional[str] = None
    created_at:   datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    class Settings:
        name = "audit_logs"
        indexes = ["actor_id", "action", "target_type"]

"""
Pydantic schemas for Transfer and Dispute APIs.
"""
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field

from app.models.actions import TransferStatus, DisputeStatus


# ── Transfer Schemas ─────────────────────────────────────────────────────────

class TransferInitiate(BaseModel):
    token_id:   int   = Field(..., gt=0)
    to_wallet:  str   = Field(..., description="Buyer's wallet address")
    price_wei:  str   = Field("0", description="Agreed price in Wei (0 for gifting)")


class TransferOut(BaseModel):
    id:                   str
    on_chain_transfer_id: Optional[int]
    token_id:             int
    from_wallet:          str
    to_wallet:            str
    price_wei:            str
    status:               TransferStatus
    tx_hash:              Optional[str]
    initiated_at:         datetime

    model_config = {"from_attributes": True}


# ── Dispute Schemas ──────────────────────────────────────────────────────────

class DisputeRaise(BaseModel):
    token_id:         int = Field(..., gt=0)
    description:      str = Field(..., min_length=10)
    evidence_ipfs_cid: str = Field("", description="Pinata CID of evidence documents")
    raised_by_wallet: str = Field(..., description="Wallet address of dispute raiser")


class VoteCast(BaseModel):
    vote_for: bool = Field(..., description="True = vote in favour of raiser")


class DisputeOut(BaseModel):
    id:                  str
    on_chain_dispute_id: Optional[int]
    token_id:            int
    raised_by_wallet:    str
    description:         str
    evidence_ipfs_cid:   str
    status:              DisputeStatus
    tx_hash:             Optional[str]
    raised_at:           datetime
    resolved_at:         Optional[datetime]

    model_config = {"from_attributes": True}

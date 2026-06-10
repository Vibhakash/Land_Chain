"""
Admin / Dashboard routes — system statistics and audit log access.
All endpoints require admin role.
"""
from typing import Annotated, List, Optional

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel

from app.api.dependencies import require_role
from app.models.actions import AuditLog
from app.models.land import LandRecord, LandStatus
from app.models.user import User, UserRole
from app.services import blockchain_service as bc

router = APIRouter(prefix="/admin", tags=["Admin / Dashboard"])


# ── Schemas ───────────────────────────────────────────────────────────────────

class DashboardStats(BaseModel):
    total_lands:     int
    pending_lands:   int
    approved_lands:  int
    rejected_lands:  int
    flagged_lands:   int
    total_users:     int
    citizens:        int
    government:      int
    bank_users:      int
    auditors:        int
    admins:          int
    on_chain_total:  Optional[int] = None   # direct from smart contract


class AuditLogOut(BaseModel):
    id:           str
    actor_id:     Optional[str]
    actor_wallet: Optional[str]
    action:       str
    target_id:    Optional[str]
    target_type:  str
    tx_hash:      Optional[str]
    notes:        Optional[str]
    created_at:   str


# ── Dashboard stats ───────────────────────────────────────────────────────────

@router.get(
    "/stats",
    response_model=DashboardStats,
    dependencies=[Depends(require_role(UserRole.admin, UserRole.government, UserRole.auditor))],
)
async def get_dashboard_stats():
    """
    Return system-wide statistics for the admin dashboard.
    Accessible by admin, government, and auditor roles.
    """
    # Land counts by status
    total_lands    = await LandRecord.count()
    pending_lands  = await LandRecord.find(LandRecord.status == LandStatus.PENDING).count()
    approved_lands = await LandRecord.find(LandRecord.status == LandStatus.APPROVED).count()
    rejected_lands = await LandRecord.find(LandRecord.status == LandStatus.REJECTED).count()
    flagged_lands  = await LandRecord.find(LandRecord.status == LandStatus.FLAGGED).count()

    # User counts by role
    total_users   = await User.count()
    citizens      = await User.find(User.role == UserRole.citizen).count()
    government    = await User.find(User.role == UserRole.government).count()
    bank_users    = await User.find(User.role == UserRole.bank).count()
    auditors      = await User.find(User.role == UserRole.auditor).count()
    admins        = await User.find(User.role == UserRole.admin).count()

    # On-chain total (live from contract)
    on_chain_total: Optional[int] = None
    try:
        svc = bc.get_blockchain()
        on_chain_total = svc.total_lands()
    except Exception:
        pass

    return DashboardStats(
        total_lands=total_lands,
        pending_lands=pending_lands,
        approved_lands=approved_lands,
        rejected_lands=rejected_lands,
        flagged_lands=flagged_lands,
        total_users=total_users,
        citizens=citizens,
        government=government,
        bank_users=bank_users,
        auditors=auditors,
        admins=admins,
        on_chain_total=on_chain_total,
    )


# ── Audit logs ────────────────────────────────────────────────────────────────

@router.get(
    "/audit-logs",
    response_model=List[AuditLogOut],
    dependencies=[Depends(require_role(UserRole.admin, UserRole.auditor))],
)
async def get_audit_logs(
    action:      Optional[str] = None,
    target_type: Optional[str] = None,
    actor_id:    Optional[str] = None,
    skip:        int = 0,
    limit:       int = Query(50, le=200),
):
    """
    Return audit log entries, newest first.
    Filterable by action, target_type, and actor_id.
    Admin and auditor only.
    """
    query = AuditLog.find()
    if action:
        query = AuditLog.find(AuditLog.action == action)
    if target_type:
        query = query.find(AuditLog.target_type == target_type)
    if actor_id:
        query = query.find(AuditLog.actor_id == actor_id)

    logs = await query.sort(-AuditLog.created_at).skip(skip).limit(limit).to_list()

    return [
        AuditLogOut(
            id=str(log.id),
            actor_id=log.actor_id,
            actor_wallet=log.actor_wallet,
            action=log.action,
            target_id=log.target_id,
            target_type=log.target_type,
            tx_hash=log.tx_hash,
            notes=log.notes,
            created_at=log.created_at.isoformat(),
        )
        for log in logs
    ]


# ── System health (extended) ──────────────────────────────────────────────────

@router.get(
    "/health-extended",
    dependencies=[Depends(require_role(UserRole.admin))],
)
async def extended_health():
    """Extended health check: MongoDB connectivity + blockchain node status. Admin only."""
    blockchain_ok = False
    chain_id      = None
    block_number  = None

    try:
        svc = bc.get_blockchain()
        blockchain_ok = svc.w3.is_connected()
        chain_id      = svc.w3.eth.chain_id
        block_number  = svc.w3.eth.block_number
    except Exception as exc:
        pass

    db_ok = True
    try:
        await User.count()
    except Exception:
        db_ok = False

    return {
        "api":        "ok",
        "mongodb":    "ok" if db_ok else "error",
        "blockchain": "ok" if blockchain_ok else "error",
        "chain_id":   chain_id,
        "block_number": block_number,
    }

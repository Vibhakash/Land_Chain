"""
Loan routes — bank-managed mortgage loans against approved land NFTs.
Loans are tracked in MongoDB only (no separate loan smart contract required).
The mortgage_status field on LandRecord is updated accordingly.
"""
from datetime import datetime, timezone
from enum import Enum
from typing import Annotated, List, Optional

from beanie import Document
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from app.api.dependencies import get_current_user, require_role
from app.models.actions import AuditLog, Notification
from app.models.land import LandRecord, LandStatus, MortgageStatus
from app.models.user import User, UserRole

router = APIRouter(prefix="/loans", tags=["Loans"])


# ── Loan document ─────────────────────────────────────────────────────────────

class LoanStatus(str, Enum):
    APPLIED   = "APPLIED"
    APPROVED  = "APPROVED"
    DISBURSED = "DISBURSED"
    REPAID    = "REPAID"
    DEFAULTED = "DEFAULTED"
    REJECTED  = "REJECTED"


class LoanRecord(Document):
    token_id:        int
    applicant_id:    str            # User._id
    applicant_wallet: str
    bank_name:       str
    loan_amount:     float          # INR
    interest_rate:   float          # Annual %
    tenure_months:   int
    purpose:         str = ""
    status:          LoanStatus = LoanStatus.APPLIED
    approved_by_id:  Optional[str] = None
    rejection_reason: Optional[str] = None
    applied_at:      datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at:      datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    class Settings:
        name = "loan_records"
        indexes = ["token_id", "applicant_id", "status"]


# ── Schemas ───────────────────────────────────────────────────────────────────

class LoanApplyRequest(BaseModel):
    token_id:      int   = Field(..., gt=0)
    bank_name:     str   = Field(..., min_length=2)
    loan_amount:   float = Field(..., gt=0)
    interest_rate: float = Field(..., gt=0)
    tenure_months: int   = Field(..., gt=0)
    purpose:       str   = ""


class LoanActionRequest(BaseModel):
    reason: Optional[str] = None


class LoanOut(BaseModel):
    id:              str
    token_id:        int
    applicant_id:    str
    applicant_wallet: str
    bank_name:       str
    loan_amount:     float
    interest_rate:   float
    tenure_months:   int
    purpose:         str
    status:          LoanStatus
    approved_by_id:  Optional[str]
    rejection_reason: Optional[str]
    applied_at:      datetime

    model_config = {"from_attributes": True}


def _loan_out(rec: LoanRecord) -> LoanOut:
    return LoanOut(
        id=str(rec.id),
        token_id=rec.token_id,
        applicant_id=rec.applicant_id,
        applicant_wallet=rec.applicant_wallet,
        bank_name=rec.bank_name,
        loan_amount=rec.loan_amount,
        interest_rate=rec.interest_rate,
        tenure_months=rec.tenure_months,
        purpose=rec.purpose,
        status=rec.status,
        approved_by_id=rec.approved_by_id,
        rejection_reason=rec.rejection_reason,
        applied_at=rec.applied_at,
    )


# ── Apply for loan ────────────────────────────────────────────────────────────

@router.post("/apply", response_model=LoanOut, status_code=status.HTTP_201_CREATED)
async def apply_for_loan(
    body: LoanApplyRequest,
    current_user: Annotated[User, Depends(get_current_user)],
):
    """
    Apply for a bank loan against an approved land parcel.
    The applicant must be the registered owner of the land.
    """
    land = await LandRecord.find_one(LandRecord.token_id == body.token_id)
    if not land:
        raise HTTPException(status_code=404, detail="Land record not found")
    if land.status != LandStatus.APPROVED:
        raise HTTPException(status_code=400, detail="Land must be APPROVED to apply for a loan")
    if current_user.wallet_address and land.owner_wallet != current_user.wallet_address.lower():
        raise HTTPException(status_code=403, detail="You are not the registered owner of this land")
    if land.mortgage_status == MortgageStatus.mortgaged:
        raise HTTPException(status_code=400, detail="Land is already mortgaged")

    record = LoanRecord(
        token_id=body.token_id,
        applicant_id=str(current_user.id),
        applicant_wallet=(current_user.wallet_address or "").lower(),
        bank_name=body.bank_name,
        loan_amount=body.loan_amount,
        interest_rate=body.interest_rate,
        tenure_months=body.tenure_months,
        purpose=body.purpose,
    )
    await record.insert()

    await AuditLog(
        actor_id=str(current_user.id),
        actor_wallet=current_user.wallet_address,
        action="LOAN_APPLY",
        target_id=str(body.token_id),
        target_type="LAND",
        notes=f"Bank: {body.bank_name}, Amount: {body.loan_amount}",
    ).insert()

    return _loan_out(record)


# ── List loans ────────────────────────────────────────────────────────────────

@router.get("/", response_model=List[LoanOut])
async def list_loans(
    current_user: Annotated[User, Depends(get_current_user)],
    token_id: Optional[int] = None,
):
    """
    List loans. Admins/bank users see all; citizens see only their own.
    """
    if current_user.role in (UserRole.admin, UserRole.bank, UserRole.government):
        query = LoanRecord.find()
        if token_id:
            query = LoanRecord.find(LoanRecord.token_id == token_id)
    else:
        query = LoanRecord.find(LoanRecord.applicant_id == str(current_user.id))
        if token_id:
            query = query.find(LoanRecord.token_id == token_id)

    records = await query.to_list()
    return [_loan_out(r) for r in records]


@router.get("/{loan_id}", response_model=LoanOut)
async def get_loan(
    loan_id: str,
    current_user: Annotated[User, Depends(get_current_user)],
):
    """Get a single loan by MongoDB ID."""
    record = await LoanRecord.get(loan_id)
    if not record:
        raise HTTPException(status_code=404, detail="Loan record not found")
    if (current_user.role not in (UserRole.admin, UserRole.bank, UserRole.government)
            and record.applicant_id != str(current_user.id)):
        raise HTTPException(status_code=403, detail="Access denied")
    return _loan_out(record)


# ── Approve loan ──────────────────────────────────────────────────────────────

@router.post("/{loan_id}/approve", response_model=LoanOut)
async def approve_loan(
    loan_id: str,
    current_user: Annotated[User, Depends(require_role(UserRole.bank, UserRole.admin))],
):
    """Approve a pending loan application. Bank/admin only."""
    record = await LoanRecord.get(loan_id)
    if not record:
        raise HTTPException(status_code=404, detail="Loan record not found")
    if record.status != LoanStatus.APPLIED:
        raise HTTPException(status_code=400, detail="Loan is not in APPLIED status")

    record.status = LoanStatus.APPROVED
    record.approved_by_id = str(current_user.id)
    record.updated_at = datetime.now(timezone.utc)
    await record.save()

    # Mark land as mortgaged
    land = await LandRecord.find_one(LandRecord.token_id == record.token_id)
    if land:
        land.mortgage_status = MortgageStatus.mortgaged
        land.mortgage_bank = record.bank_name
        land.updated_at = datetime.now(timezone.utc)
        await land.save()

    await AuditLog(
        actor_id=str(current_user.id),
        action="LOAN_APPROVE",
        target_id=str(record.token_id),
        target_type="LAND",
        notes=f"Loan ID: {loan_id}",
    ).insert()

    # Notify applicant
    applicant = await User.get(record.applicant_id)
    if applicant:
        await Notification(
            user_id=str(applicant.id),
            title="Loan Approved",
            message=f"Your loan of INR {record.loan_amount:,.0f} from {record.bank_name} has been approved.",
            notif_type="approval",
        ).insert()

    return _loan_out(record)


# ── Reject loan ───────────────────────────────────────────────────────────────

@router.post("/{loan_id}/reject", response_model=LoanOut)
async def reject_loan(
    loan_id: str,
    body: LoanActionRequest,
    current_user: Annotated[User, Depends(require_role(UserRole.bank, UserRole.admin))],
):
    """Reject a loan application. Bank/admin only."""
    record = await LoanRecord.get(loan_id)
    if not record:
        raise HTTPException(status_code=404, detail="Loan record not found")

    record.status = LoanStatus.REJECTED
    record.rejection_reason = body.reason
    record.updated_at = datetime.now(timezone.utc)
    await record.save()

    await AuditLog(
        actor_id=str(current_user.id),
        action="LOAN_REJECT",
        target_id=str(record.token_id),
        target_type="LAND",
        notes=body.reason,
    ).insert()

    applicant = await User.get(record.applicant_id)
    if applicant:
        await Notification(
            user_id=str(applicant.id),
            title="Loan Rejected",
            message=f"Your loan application from {record.bank_name} was rejected. Reason: {body.reason or 'Not specified'}",
            notif_type="rejection",
        ).insert()

    return _loan_out(record)


# ── Mark as disbursed ─────────────────────────────────────────────────────────

@router.post("/{loan_id}/disburse", response_model=LoanOut)
async def disburse_loan(
    loan_id: str,
    current_user: Annotated[User, Depends(require_role(UserRole.bank, UserRole.admin))],
):
    """Mark an approved loan as disbursed. Bank/admin only."""
    record = await LoanRecord.get(loan_id)
    if not record:
        raise HTTPException(status_code=404, detail="Loan record not found")
    if record.status != LoanStatus.APPROVED:
        raise HTTPException(status_code=400, detail="Loan must be APPROVED before disbursement")

    record.status = LoanStatus.DISBURSED
    record.updated_at = datetime.now(timezone.utc)
    await record.save()

    return _loan_out(record)


# ── Mark as repaid ────────────────────────────────────────────────────────────

@router.post("/{loan_id}/repaid", response_model=LoanOut)
async def mark_repaid(
    loan_id: str,
    current_user: Annotated[User, Depends(require_role(UserRole.bank, UserRole.admin))],
):
    """Mark a loan as fully repaid and release the mortgage. Bank/admin only."""
    record = await LoanRecord.get(loan_id)
    if not record:
        raise HTTPException(status_code=404, detail="Loan record not found")

    record.status = LoanStatus.REPAID
    record.updated_at = datetime.now(timezone.utc)
    await record.save()

    # Release mortgage on the land
    land = await LandRecord.find_one(LandRecord.token_id == record.token_id)
    if land:
        land.mortgage_status = MortgageStatus.discharged
        land.mortgage_bank = None
        land.updated_at = datetime.now(timezone.utc)
        await land.save()

    await AuditLog(
        actor_id=str(current_user.id),
        action="LOAN_REPAID",
        target_id=str(record.token_id),
        target_type="LAND",
    ).insert()

    applicant = await User.get(record.applicant_id)
    if applicant:
        await Notification(
            user_id=str(applicant.id),
            title="Loan Repaid - Mortgage Discharged",
            message=f"Your loan from {record.bank_name} is fully repaid. Mortgage on Land NFT #{record.token_id} has been discharged.",
            notif_type="info",
        ).insert()

    return _loan_out(record)

"""
Certificate routes — issue, verify, revoke, and reissue land certificates.
Backed by the LandCertificate smart contract.
"""
from datetime import datetime, timezone
from typing import Annotated, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel

from app.api.dependencies import get_current_user, require_role
from app.models.actions import AuditLog, Notification
from app.models.land import LandRecord, LandStatus
from app.models.user import User, UserRole
from app.services import blockchain_service as bc
from app.services import pinata_service

router = APIRouter(prefix="/certificates", tags=["Certificates"])


# ── Schemas ───────────────────────────────────────────────────────────────────

class CertificateIssueRequest(BaseModel):
    token_id:        int
    pdf_ipfs_cid:    str
    metadata_cid:    Optional[str] = ""


class CertificateRevokeRequest(BaseModel):
    token_id: int
    reason:   str


class CertificateVerifyOut(BaseModel):
    token_id:          int
    is_valid:          bool
    pdf_ipfs_cid:      str
    pdf_gateway_url:   str
    issued_by:         str
    issued_at:         int       # unix timestamp
    revocation_reason: str


# ── Issue certificate ─────────────────────────────────────────────────────────

@router.post("/issue", status_code=status.HTTP_201_CREATED)
async def issue_certificate(
    body: CertificateIssueRequest,
    current_user: Annotated[User, Depends(require_role(UserRole.government, UserRole.admin))],
):
    """
    Issue a digital land certificate anchored to the blockchain.
    Requires the land to be APPROVED. Government/admin only.

    The PDF CID must be uploaded to Pinata first via POST /documents/upload.
    """
    # Verify land is approved
    land = await LandRecord.find_one(LandRecord.token_id == body.token_id)
    if not land:
        raise HTTPException(status_code=404, detail="Land record not found")
    if land.status != LandStatus.APPROVED:
        raise HTTPException(status_code=400, detail="Land must be APPROVED before issuing a certificate")

    svc = bc.get_blockchain()
    try:
        result = svc.issue_certificate(body.token_id, body.pdf_ipfs_cid, body.metadata_cid or "")
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Blockchain error: {exc}")

    if result.get("status") != 1:
        raise HTTPException(status_code=502, detail="On-chain transaction reverted")

    await AuditLog(
        actor_id=str(current_user.id),
        actor_wallet=current_user.wallet_address,
        action="ISSUE_CERTIFICATE",
        target_id=str(body.token_id),
        target_type="LAND",
        tx_hash=result.get("tx_hash"),
    ).insert()

    # Notify the land owner
    owner_user = await User.find_one(User.wallet_address == land.owner_wallet)
    if owner_user:
        await Notification(
            user_id=str(owner_user.id),
            title="Land Certificate Issued",
            message=f"Your digital land certificate for Survey {land.survey_number} has been issued.",
            notif_type="approval",
        ).insert()

    return {
        "message": "Certificate issued successfully",
        "token_id": body.token_id,
        "pdf_cid": body.pdf_ipfs_cid,
        "pdf_gateway_url": pinata_service.get_gateway_url(body.pdf_ipfs_cid),
        "tx_hash": result.get("tx_hash"),
    }


# ── Verify certificate ────────────────────────────────────────────────────────

@router.get("/{token_id}/verify", response_model=CertificateVerifyOut)
async def verify_certificate(token_id: int):
    """
    Publicly verify a land certificate on-chain.
    No authentication required — anyone can verify.
    """
    svc = bc.get_blockchain()
    try:
        result = svc.verify_certificate(token_id)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Blockchain error: {exc}")

    return CertificateVerifyOut(
        token_id=token_id,
        is_valid=result["isValid"],
        pdf_ipfs_cid=result["pdfIpfsCid"],
        pdf_gateway_url=pinata_service.get_gateway_url(result["pdfIpfsCid"]) if result["pdfIpfsCid"] else "",
        issued_by=result["issuedBy"],
        issued_at=result["issuedAt"],
        revocation_reason=result["revocationReason"],
    )


# ── Revoke certificate ────────────────────────────────────────────────────────

@router.post("/{token_id}/revoke")
async def revoke_certificate(
    token_id: int,
    body: CertificateRevokeRequest,
    current_user: Annotated[User, Depends(require_role(UserRole.government, UserRole.admin))],
):
    """Revoke a land certificate. Government/admin only."""
    svc = bc.get_blockchain()
    try:
        fn = svc.certificate.functions.revokeCertificate(token_id, body.reason)
        result = svc._send_tx(fn)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Blockchain error: {exc}")

    if result.get("status") != 1:
        raise HTTPException(status_code=502, detail="On-chain transaction reverted")

    await AuditLog(
        actor_id=str(current_user.id),
        action="REVOKE_CERTIFICATE",
        target_id=str(token_id),
        target_type="LAND",
        tx_hash=result.get("tx_hash"),
        notes=body.reason,
    ).insert()

    return {
        "message": "Certificate revoked",
        "token_id": token_id,
        "reason": body.reason,
        "tx_hash": result.get("tx_hash"),
    }


# ── Reissue certificate ───────────────────────────────────────────────────────

@router.post("/{token_id}/reissue")
async def reissue_certificate(
    token_id: int,
    body: CertificateIssueRequest,
    current_user: Annotated[User, Depends(require_role(UserRole.government, UserRole.admin))],
):
    """Reissue a certificate after ownership transfer. Government/admin only."""
    svc = bc.get_blockchain()
    try:
        fn = svc.certificate.functions.reissueCertificate(token_id, body.pdf_ipfs_cid, body.metadata_cid or "")
        result = svc._send_tx(fn)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Blockchain error: {exc}")

    if result.get("status") != 1:
        raise HTTPException(status_code=502, detail="On-chain transaction reverted")

    await AuditLog(
        actor_id=str(current_user.id),
        action="REISSUE_CERTIFICATE",
        target_id=str(token_id),
        target_type="LAND",
        tx_hash=result.get("tx_hash"),
    ).insert()

    return {
        "message": "Certificate reissued successfully",
        "token_id": token_id,
        "pdf_cid": body.pdf_ipfs_cid,
        "pdf_gateway_url": pinata_service.get_gateway_url(body.pdf_ipfs_cid),
        "tx_hash": result.get("tx_hash"),
    }

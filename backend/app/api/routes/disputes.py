"""
Dispute routes — raise, list, vote, and resolve land disputes.
"""
from datetime import datetime, timezone
from typing import Annotated, List, Optional

from fastapi import APIRouter, Depends, HTTPException, status

from app.api.dependencies import get_current_user, require_role
from app.models.actions import AuditLog, DisputeRecord, DisputeStatus, Notification
from app.models.user import User, UserRole
from app.schemas.transfer import DisputeOut, DisputeRaise, VoteCast
from app.services import blockchain_service as bc
from app.services import email_service
from app.services import sms_service

router = APIRouter(prefix="/disputes", tags=["Disputes"])


def _dispute_out(rec: DisputeRecord) -> DisputeOut:
    return DisputeOut(
        id=str(rec.id),
        on_chain_dispute_id=rec.on_chain_dispute_id,
        token_id=rec.token_id,
        raised_by_wallet=rec.raised_by_wallet,
        description=rec.description,
        evidence_ipfs_cid=rec.evidence_ipfs_cid,
        status=rec.status,
        tx_hash=rec.tx_hash,
        raised_at=rec.raised_at,
        resolved_at=rec.resolved_at,
    )


# ── Raise a dispute ───────────────────────────────────────────────────────────

@router.post("/raise", response_model=DisputeOut, status_code=status.HTTP_201_CREATED)
async def raise_dispute(
    body: DisputeRaise,
    current_user: Annotated[User, Depends(get_current_user)],
):
    """
    Raise a dispute against a land parcel.
    Anyone can raise a dispute; the backend admin wallet submits it on-chain.

    Flow:
    1. Save dispute record in DB (status=OPEN)
    2. Emit on-chain raiseDispute() transaction via admin wallet
    3. Store on_chain_dispute_id from the emitted event
    """
    svc = bc.get_blockchain()
    try:
        fn = svc.dispute.functions.raiseDispute(
            body.token_id,
            body.description,
            body.evidence_ipfs_cid,
        )
        result = svc._send_tx(fn, gas=400_000)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Blockchain error: {exc}")

    if result.get("status") != 1:
        raise HTTPException(status_code=502, detail="On-chain transaction reverted")

    # Parse DisputeRaised event to get the on-chain dispute ID
    on_chain_id: Optional[int] = None
    try:
        tx_hex = result["tx_hash"]
        if isinstance(tx_hex, str) and tx_hex.startswith("0x"):
            tx_hex = tx_hex[2:]
        receipt = svc.w3.eth.get_transaction_receipt(
            bytes.fromhex(tx_hex)
        )
        events = svc.dispute.events.DisputeRaised().process_receipt(receipt)
        if events:
            on_chain_id = events[0]["args"]["disputeId"]
    except Exception:
        pass

    record = DisputeRecord(
        on_chain_dispute_id=on_chain_id,
        token_id=body.token_id,
        raised_by_wallet=body.raised_by_wallet.lower(),
        description=body.description,
        evidence_ipfs_cid=body.evidence_ipfs_cid,
        tx_hash=result.get("tx_hash"),
    )
    await record.insert()

    await AuditLog(
        actor_id=str(current_user.id),
        actor_wallet=current_user.wallet_address,
        action="RAISE_DISPUTE",
        target_id=str(body.token_id),
        target_type="DISPUTE",
        tx_hash=result.get("tx_hash"),
    ).insert()

    return _dispute_out(record)


# ── List disputes ─────────────────────────────────────────────────────────────

@router.get("/", response_model=List[DisputeOut])
async def list_disputes(
    token_id: Optional[int] = None,
    status_filter: Optional[DisputeStatus] = None,
):
    """List disputes. Filter by token_id or status."""
    query = DisputeRecord.find()
    if token_id is not None:
        query = DisputeRecord.find(DisputeRecord.token_id == token_id)
    if status_filter:
        query = query.find(DisputeRecord.status == status_filter)
    records = await query.to_list()
    return [_dispute_out(r) for r in records]


@router.get("/{dispute_db_id}", response_model=DisputeOut)
async def get_dispute(dispute_db_id: str):
    """Get a single dispute by its MongoDB ID."""
    record = await DisputeRecord.get(dispute_db_id)
    if not record:
        raise HTTPException(status_code=404, detail="Dispute not found")
    return _dispute_out(record)


# ── Vote ──────────────────────────────────────────────────────────────────────

@router.post("/{dispute_db_id}/vote", response_model=DisputeOut)
async def cast_vote(
    dispute_db_id: str,
    body: VoteCast,
    current_user: Annotated[User, Depends(require_role(
        UserRole.government, UserRole.auditor, UserRole.admin
    ))],
):
    """
    Cast a vote on an open dispute.
    Allowed roles: government, auditor, admin.
    """
    record = await DisputeRecord.get(dispute_db_id)
    if not record:
        raise HTTPException(status_code=404, detail="Dispute not found")
    if record.on_chain_dispute_id is None:
        raise HTTPException(
            status_code=400,
            detail="on_chain_dispute_id not set — cannot vote yet"
        )
    if record.status != DisputeStatus.OPEN:
        raise HTTPException(status_code=400, detail="Dispute is not OPEN")

    svc = bc.get_blockchain()
    try:
        result = svc.cast_vote(record.on_chain_dispute_id, body.vote_for)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Blockchain error: {exc}")

    if result.get("status") != 1:
        raise HTTPException(status_code=502, detail="On-chain vote transaction reverted")

    await AuditLog(
        actor_id=str(current_user.id),
        actor_wallet=current_user.wallet_address,
        action="VOTE_DISPUTE",
        target_id=str(record.token_id),
        target_type="DISPUTE",
        tx_hash=result.get("tx_hash"),
        notes=f"vote_for={body.vote_for}",
    ).insert()

    return _dispute_out(record)


# ── Resolve ───────────────────────────────────────────────────────────────────

@router.post("/{dispute_db_id}/resolve", response_model=DisputeOut)
async def resolve_dispute(
    dispute_db_id: str,
    current_user: Annotated[User, Depends(require_role(
        UserRole.government, UserRole.admin
    ))],
):
    """
    Resolve an open dispute once the quorum threshold has been reached.
    Government/admin only.
    """
    record = await DisputeRecord.get(dispute_db_id)
    if not record:
        raise HTTPException(status_code=404, detail="Dispute not found")
    if record.on_chain_dispute_id is None:
        raise HTTPException(status_code=400, detail="on_chain_dispute_id not set")
    if record.status != DisputeStatus.OPEN:
        raise HTTPException(status_code=400, detail="Dispute is not OPEN")

    svc = bc.get_blockchain()
    try:
        result = svc.resolve_dispute(record.on_chain_dispute_id)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Blockchain error: {exc}")

    if result.get("status") != 1:
        raise HTTPException(status_code=502, detail="On-chain resolve transaction reverted")

    # Read the outcome from the chain
    try:
        on_chain = svc.dispute.functions.getDispute(record.on_chain_dispute_id).call()
        # on_chain[5] = outcome (0=OPEN, 1=FOR, 2=AGAINST in LandDispute.sol)
        outcome_val = on_chain[5] if len(on_chain) > 5 else 0
        if outcome_val == 1:
            record.status = DisputeStatus.RESOLVED_FOR
        elif outcome_val == 2:
            record.status = DisputeStatus.RESOLVED_AGAINST
        else:
            record.status = DisputeStatus.RESOLVED_FOR  # fallback
    except Exception:
        record.status = DisputeStatus.RESOLVED_FOR

    record.resolved_at = datetime.now(timezone.utc)
    record.tx_hash = result.get("tx_hash")
    await record.save()

    await AuditLog(
        actor_id=str(current_user.id),
        action="RESOLVE_DISPUTE",
        target_id=str(record.token_id),
        target_type="DISPUTE",
        tx_hash=result.get("tx_hash"),
    ).insert()

    # Notify the disputing party
    raiser = await User.find_one(User.wallet_address == record.raised_by_wallet)
    if raiser:
        await Notification(
            user_id=str(raiser.id),
            title=f"Dispute {record.status}",
            message=f"Your dispute on Land NFT #{record.token_id} has been resolved: {record.status}",
            notif_type="dispute",
        ).insert()
        try:
            # Send email dispute resolved notice
            await email_service.send_email(
                raiser.email,
                f"LandChain — Dispute Resolved: {record.status}",
                f"""
                <h2>Hi {raiser.full_name},</h2>
                <p>The dispute you raised on Land NFT <strong>#{record.token_id}</strong> has been resolved.</p>
                <p><strong>New Status:</strong> {record.status}</p>
                <p>— LandChain Team</p>
                """
            )
            if raiser.phone_number:
                await sms_service.send_dispute_notice(
                    raiser.phone_number, raiser.full_name, record.token_id, str(record.status)
                )
        except Exception:
            pass

    return _dispute_out(record)

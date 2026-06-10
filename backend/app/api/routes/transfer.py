"""
Transfer routes — initiate and manage land transfers.
"""
from datetime import datetime, timezone
from typing import Annotated, List

from fastapi import APIRouter, Depends, HTTPException

from app.api.dependencies import get_current_user, require_role
from app.models.actions import AuditLog, Notification, TransferRecord, TransferStatus
from app.models.user import User, UserRole
from app.schemas.transfer import TransferInitiate, TransferOut
from app.services import blockchain_service as bc
from app.services import email_service
from app.services import sms_service

router = APIRouter(prefix="/transfer", tags=["Transfer"])


def _transfer_out(rec: TransferRecord) -> TransferOut:
    return TransferOut(
        id=str(rec.id),
        on_chain_transfer_id=rec.on_chain_transfer_id,
        token_id=rec.token_id,
        from_wallet=rec.from_wallet,
        to_wallet=rec.to_wallet,
        price_wei=rec.price_wei,
        status=rec.status,
        tx_hash=rec.tx_hash,
        initiated_at=rec.initiated_at,
    )


@router.post("/initiate", response_model=TransferOut, status_code=201)
async def initiate_transfer(
    body: TransferInitiate,
    current_user: Annotated[User, Depends(get_current_user)],
):
    """
    Record a new transfer intent in the database.
    The actual escrow locking is done by the buyer via the frontend
    (connecting their own MetaMask wallet to call buyerConfirmAndLock).
    """
    if not current_user.wallet_address:
        raise HTTPException(status_code=400, detail="Link your wallet before initiating a transfer")

    record = TransferRecord(
        token_id=body.token_id,
        from_wallet=current_user.wallet_address.lower(),
        to_wallet=body.to_wallet.lower(),
        price_wei=body.price_wei,
        initiated_by=str(current_user.id),
    )
    await record.insert()

    await AuditLog(
        actor_id=str(current_user.id),
        actor_wallet=current_user.wallet_address,
        action="INITIATE_TRANSFER",
        target_id=str(body.token_id),
        target_type="TRANSFER",
    ).insert()

    # Notify the buyer
    buyer_user = await User.find_one(User.wallet_address == body.to_wallet.lower())
    if buyer_user:
        try:
            await email_service.send_transfer_update(
                buyer_user.email, buyer_user.full_name, record.token_id, "INITIATED"
            )
            if buyer_user.phone_number:
                await sms_service.send_transfer_update(
                    buyer_user.phone_number, buyer_user.full_name, record.token_id, "INITIATED"
                )
        except Exception:
            pass

    return _transfer_out(record)


@router.get("/", response_model=List[TransferOut])
async def list_transfers(current_user: Annotated[User, Depends(get_current_user)]):
    """
    List transfers. Admins/government see all; others see only their own.
    """
    if current_user.role in (UserRole.admin, UserRole.government):
        records = await TransferRecord.find_all().to_list()
    else:
        from beanie.operators import Or
        wallet = (current_user.wallet_address or "").lower()
        records = await TransferRecord.find(
            Or(
                TransferRecord.from_wallet == wallet,
                TransferRecord.to_wallet == wallet
            )
        ).to_list()
    return [_transfer_out(r) for r in records]


@router.get("/{transfer_db_id}", response_model=TransferOut)
async def get_transfer(
    transfer_db_id: str,
    current_user: Annotated[User, Depends(get_current_user)],
):
    """Fetch a single transfer record by its MongoDB ID."""
    record = await TransferRecord.get(transfer_db_id)
    if not record:
        raise HTTPException(status_code=404, detail="Transfer record not found")
    return _transfer_out(record)


@router.post("/{transfer_db_id}/gov-approve", response_model=TransferOut)
async def gov_approve_transfer(
    transfer_db_id: str,
    current_user: Annotated[User, Depends(require_role(UserRole.government, UserRole.admin))],
):
    """
    Government approves an on-chain transfer.
    Requires ``on_chain_transfer_id`` to be set (buyer must have locked escrow first).
    """
    record = await TransferRecord.get(transfer_db_id)
    if not record:
        raise HTTPException(status_code=404, detail="Transfer record not found")
    if record.on_chain_transfer_id is None:
        raise HTTPException(
            status_code=400,
            detail="on_chain_transfer_id not set — buyer must lock escrow first"
        )

    svc = bc.get_blockchain()
    try:
        result = svc.gov_approve_transfer(record.on_chain_transfer_id)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Blockchain error: {exc}")

    if result.get("status") != 1:
        raise HTTPException(status_code=502, detail="On-chain transaction reverted")

    record.status = TransferStatus.GOV_APPROVED
    record.tx_hash = result.get("tx_hash")
    record.updated_at = datetime.now(timezone.utc)
    await record.save()

    await AuditLog(
        actor_id=str(current_user.id),
        action="GOV_APPROVE_TRANSFER",
        target_id=str(record.token_id),
        target_type="TRANSFER",
        tx_hash=result.get("tx_hash"),
    ).insert()

    # Notify buyer and seller
    for wallet in [record.from_wallet, record.to_wallet]:
        user = await User.find_one(User.wallet_address == wallet)
        if user:
            await Notification(
                user_id=str(user.id),
                title="Transfer Approved ✅",
                message=f"Land NFT #{record.token_id} transfer has been government-approved.",
                notif_type="transfer",
            ).insert()
            try:
                await email_service.send_transfer_update(
                    user.email, user.full_name, record.token_id, "GOV_APPROVED"
                )
                if user.phone_number:
                    await sms_service.send_transfer_update(
                        user.phone_number, user.full_name, record.token_id, "GOV_APPROVED"
                    )
            except Exception:
                pass

    return _transfer_out(record)


@router.patch("/{transfer_db_id}/set-on-chain-id", response_model=TransferOut)
async def set_on_chain_transfer_id(
    transfer_db_id: str,
    on_chain_transfer_id: int,
    current_user: Annotated[User, Depends(get_current_user)],
):
    """
    After the buyer calls ``buyerConfirmAndLock()`` on the LandTransfer smart contract
    from their own MetaMask wallet, they must call this endpoint to store the resulting
    on-chain transfer ID so the government can approve it via ``/gov-approve``.
    """
    record = await TransferRecord.get(transfer_db_id)
    if not record:
        raise HTTPException(status_code=404, detail="Transfer record not found")

    wallet = (current_user.wallet_address or "").lower()
    if record.to_wallet != wallet and current_user.role not in (UserRole.admin, UserRole.government):
        raise HTTPException(status_code=403, detail="Only the buyer or an admin can set the on-chain ID")

    record.on_chain_transfer_id = on_chain_transfer_id
    record.status = TransferStatus.BUYER_LOCKED
    record.updated_at = datetime.now(timezone.utc)
    await record.save()

    await AuditLog(
        actor_id=str(current_user.id),
        actor_wallet=current_user.wallet_address,
        action="SET_ON_CHAIN_TRANSFER_ID",
        target_id=str(record.token_id),
        target_type="TRANSFER",
        notes=f"on_chain_transfer_id={on_chain_transfer_id}",
    ).insert()

    # Notify the seller
    seller_user = await User.find_one(User.wallet_address == record.from_wallet)
    if seller_user:
        try:
            await email_service.send_transfer_update(
                seller_user.email, seller_user.full_name, record.token_id, "BUYER_LOCKED"
            )
            if seller_user.phone_number:
                await sms_service.send_transfer_update(
                    seller_user.phone_number, seller_user.full_name, record.token_id, "BUYER_LOCKED"
                )
        except Exception:
            pass

    return _transfer_out(record)


@router.post("/{transfer_db_id}/cancel", response_model=TransferOut)
async def cancel_transfer(
    transfer_db_id: str,
    current_user: Annotated[User, Depends(get_current_user)],
):
    """Cancel a transfer that has not yet been government-approved."""
    record = await TransferRecord.get(transfer_db_id)
    if not record:
        raise HTTPException(status_code=404, detail="Transfer record not found")
    if record.status == TransferStatus.COMPLETED:
        raise HTTPException(status_code=400, detail="Cannot cancel a completed transfer")
    if record.status == TransferStatus.GOV_APPROVED:
        raise HTTPException(status_code=400, detail="Cannot cancel — already government-approved")

    wallet = (current_user.wallet_address or "").lower()
    if record.from_wallet != wallet and current_user.role != UserRole.admin:
        raise HTTPException(status_code=403, detail="Only the seller or an admin can cancel")

    record.status = TransferStatus.CANCELLED
    record.updated_at = datetime.now(timezone.utc)
    await record.save()

    await AuditLog(
        actor_id=str(current_user.id),
        action="CANCEL_TRANSFER",
        target_id=str(record.token_id),
        target_type="TRANSFER",
    ).insert()

    # Notify buyer and seller
    for wallet in [record.from_wallet, record.to_wallet]:
        user = await User.find_one(User.wallet_address == wallet)
        if user:
            try:
                await email_service.send_transfer_update(
                    user.email, user.full_name, record.token_id, "CANCELLED"
                )
                if user.phone_number:
                    await sms_service.send_transfer_update(
                        user.phone_number, user.full_name, record.token_id, "CANCELLED"
                    )
            except Exception:
                pass

    return _transfer_out(record)

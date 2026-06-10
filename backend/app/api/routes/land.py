"""
Land registration routes.
Option A: admin wallet pays gas and calls the smart contract on behalf of the user.
"""
from datetime import datetime, timezone
from typing import Annotated, Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.api.dependencies import get_current_user, require_role
from app.models.actions import AuditLog, Notification
from app.models.land import (
    CoOwner,
    LandRecord,
    LandStatus,
    MeasurementUnit,
)
from app.models.user import User, UserRole
from app.schemas.land import LandActionRequest, LandOut, LandRegisterRequest, CoOwnerOut
from app.services import blockchain_service as bc
from app.services import email_service
from app.services import sms_service
from app.services import pinata_service

router = APIRouter(prefix="/land", tags=["Land"])


# ── Area conversion helper ────────────────────────────────────────────────────

_TO_SQFT: Dict[str, float] = {
    MeasurementUnit.sqft:    1.0,
    MeasurementUnit.sqm:     10.7639,
    MeasurementUnit.acres:   43_560.0,
    MeasurementUnit.cents:   435.6,
    MeasurementUnit.guntas:  1_089.0,
    MeasurementUnit.hectares: 107_639.0,
}


def _to_sqft(value: float, unit: str) -> float:
    multiplier = _TO_SQFT.get(unit, 1.0)
    return round(value * multiplier, 4)


# ── Serialiser ────────────────────────────────────────────────────────────────

def _land_out(rec: LandRecord) -> LandOut:
    co_owners_out = [
        CoOwnerOut(
            full_name=co.full_name,
            id_hash=co.id_hash,
            contact=co.contact,
            share_percent=co.share_percent,
        )
        for co in (rec.co_owners or [])
    ]
    return LandOut(
        id=str(rec.id),
        token_id=rec.token_id,
        tx_hash=rec.tx_hash,
        token_uri_cid=rec.token_uri_cid,

        document_cids=rec.document_cids or [],
        image_cids=rec.image_cids or [],
        ipfs_doc_hash=rec.ipfs_doc_hash,
        ipfs_image_hash=rec.ipfs_image_hash,

        survey_number=rec.survey_number,
        plot_number=rec.plot_number,
        title=rec.title,
        land_type=rec.land_type,
        total_area=rec.total_area,
        measurement_unit=rec.measurement_unit,
        area_sqft=rec.area_sqft,
        land_shape=rec.land_shape,

        state=rec.state,
        district=rec.district,
        taluk=rec.taluk,
        village=rec.village,
        full_address=rec.full_address,
        pincode=rec.pincode,
        landmark=rec.landmark,
        municipality=rec.municipality,
        gps_coordinates=rec.gps_coordinates,
        map_pin=rec.map_pin,

        owner_wallet=rec.owner_wallet,
        owner_full_name=rec.owner_full_name,
        owner_id_hash=rec.owner_id_hash,
        owner_contact=rec.owner_contact,
        owner_email=rec.owner_email,
        co_owners=co_owners_out,
        ownership_type=rec.ownership_type,
        acquisition_date=rec.acquisition_date,
        acquisition_mode=rec.acquisition_mode,
        previous_owner=rec.previous_owner,

        purchase_price=rec.purchase_price,
        market_value=rec.market_value,
        stamp_duty=rec.stamp_duty,
        registration_fee=rec.registration_fee,
        mortgage_status=rec.mortgage_status,
        mortgage_bank=rec.mortgage_bank,
        outstanding_dues=rec.outstanding_dues,

        water_source=rec.water_source,
        electricity_connection=rec.electricity_connection,
        road_access=rec.road_access,
        soil_type=rec.soil_type,
        crop_details=rec.crop_details,
        construction_available=rec.construction_available,
        building_type=rec.building_type,
        number_of_floors=rec.number_of_floors,
        year_of_construction=rec.year_of_construction,

        encumbrance_status=rec.encumbrance_status,
        court_case_number=rec.court_case_number,
        mutation_status=rec.mutation_status,
        conversion_status=rec.conversion_status,
        zoning_classification=rec.zoning_classification,

        status=rec.status,
        rejection_reason=rec.rejection_reason,
        registered_at=rec.registered_at,
    )


def _build_metadata(body: LandRegisterRequest, area_sqft: float, owner_id_hash: Optional[str]) -> Dict[str, Any]:
    """
    Build the NFT-standard metadata JSON that will be uploaded to Pinata IPFS.
    The returned CID becomes the tokenURI on the blockchain.
    """
    return {
        "name": body.title or f"Land Parcel — Survey {body.survey_number}",
        "description": (
            f"{body.land_type} land at {body.village}, {body.district}, {body.state}. "
            f"Survey: {body.survey_number}."
        ),
        "image": body.image_cids[0] if body.image_cids else "",
        "external_url": "",
        "attributes": [
            {"trait_type": "Survey Number",       "value": body.survey_number},
            {"trait_type": "Plot Number",         "value": body.plot_number or ""},
            {"trait_type": "Land Type",           "value": body.land_type},
            {"trait_type": "Total Area",          "value": body.total_area, "display_type": "number"},
            {"trait_type": "Measurement Unit",    "value": body.measurement_unit},
            {"trait_type": "Area (sqft)",         "value": area_sqft,       "display_type": "number"},
            {"trait_type": "Land Shape",          "value": body.land_shape or ""},
            {"trait_type": "State",               "value": body.state},
            {"trait_type": "District",            "value": body.district},
            {"trait_type": "Taluk",               "value": body.taluk},
            {"trait_type": "Village",             "value": body.village},
            {"trait_type": "Pincode",             "value": body.pincode or ""},
            {"trait_type": "Municipality",        "value": body.municipality or ""},
            {"trait_type": "Owner",               "value": body.owner_full_name or body.owner_wallet},
            {"trait_type": "Owner ID Hash",       "value": owner_id_hash or ""},
            {"trait_type": "Ownership Type",      "value": body.ownership_type},
            {"trait_type": "Acquisition Mode",    "value": body.acquisition_mode or ""},
            {"trait_type": "Purchase Price (INR)", "value": body.purchase_price or 0, "display_type": "number"},
            {"trait_type": "Market Value (INR)",  "value": body.market_value or 0,   "display_type": "number"},
            {"trait_type": "Mortgage Status",     "value": body.mortgage_status},
            {"trait_type": "Encumbrance Status",  "value": body.encumbrance_status},
            {"trait_type": "Mutation Status",     "value": body.mutation_status},
            {"trait_type": "Zoning",              "value": body.zoning_classification},
            {"trait_type": "Water Source",        "value": body.water_source,        "display_type": "boolean"},
            {"trait_type": "Electricity",         "value": body.electricity_connection, "display_type": "boolean"},
            {"trait_type": "Road Access",         "value": body.road_access,         "display_type": "boolean"},
            {"trait_type": "Construction",        "value": body.construction_available, "display_type": "boolean"},
            {"trait_type": "Building Type",       "value": body.building_type},
        ],
        "documents": body.document_cids,
        "images":    body.image_cids,
        "gps_coordinates": body.gps_coordinates,
        "map_pin":   body.map_pin or "",
    }


# ── Register ──────────────────────────────────────────────────────────────────

@router.post("/register", response_model=LandOut, status_code=status.HTTP_201_CREATED)
async def register_land(
    body: LandRegisterRequest,
    current_user: Annotated[User, Depends(get_current_user)],
):
    """
    Register a land parcel on the blockchain.

    Flow:
    1. Validate survey number uniqueness in DB
    2. Normalise area to sqft
    3. Hash national ID if provided
    4. Build + upload NFT metadata JSON to Pinata IPFS → get tokenURI CID
    5. Call registerLand() on-chain via admin wallet
    6. Save comprehensive LandRecord to MongoDB
    7. Send confirmation email (non-blocking)
    """
    # 1. Guard: duplicate survey number
    existing = await LandRecord.find_one(LandRecord.survey_number == body.survey_number)
    if existing:
        raise HTTPException(status_code=400, detail="Survey number already registered")

    # 2. Area normalisation
    area_sqft = _to_sqft(body.total_area, body.measurement_unit)

    # 3. Hash national ID
    owner_id_hash = (
        LandRecord.hash_id(body.owner_national_id)
        if body.owner_national_id
        else None
    )

    # Derive backward-compat single-CID fields
    ipfs_doc_hash   = body.document_cids[0] if body.document_cids else ""
    ipfs_image_hash = body.image_cids[0]    if body.image_cids    else ""

    # 4. Build + upload metadata JSON to IPFS
    metadata = _build_metadata(body, area_sqft, owner_id_hash)
    try:
        token_uri_cid = await pinata_service.upload_json(
            metadata, name=f"LandChain-{body.survey_number}"
        )
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"IPFS metadata upload failed: {exc}")

    # 5. On-chain registration (admin wallet signs)
    svc = bc.get_blockchain()
    try:
        result = svc.register_land(
            survey_number=body.survey_number,
            ipfs_doc_hash=ipfs_doc_hash,
            ipfs_image_hash=ipfs_image_hash,
            area_sqft=int(area_sqft),
            gps_coordinates=body.gps_coordinates,
            land_type=body.land_type,
            state=body.state,
            district=body.district,
            taluk=body.taluk,
            village=body.village,
            token_uri=f"ipfs://{token_uri_cid}",
        )
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Blockchain error: {exc}")

    if result.get("status") != 1:
        raise HTTPException(status_code=502, detail="On-chain transaction reverted")

    # 6. Build co-owner list (hash their IDs too)
    co_owners = []
    for co in (body.co_owners or []):
        co_owners.append(
            CoOwner(
                full_name=co.full_name,
                id_hash=LandRecord.hash_id(co.id_hash) if co.id_hash else None,
                contact=co.contact,
                share_percent=co.share_percent,
            )
        )

    # 7. Save to DB
    land = LandRecord(
        token_id=result.get("token_id"),
        tx_hash=result.get("tx_hash"),
        token_uri_cid=token_uri_cid,

        document_cids=body.document_cids,
        image_cids=body.image_cids,
        ipfs_doc_hash=ipfs_doc_hash,
        ipfs_image_hash=ipfs_image_hash,

        survey_number=body.survey_number,
        plot_number=body.plot_number,
        title=body.title,
        land_type=body.land_type,
        total_area=body.total_area,
        measurement_unit=body.measurement_unit,
        area_sqft=area_sqft,
        land_shape=body.land_shape,

        state=body.state,
        district=body.district,
        taluk=body.taluk,
        village=body.village,
        full_address=body.full_address,
        pincode=body.pincode,
        landmark=body.landmark,
        municipality=body.municipality,
        gps_coordinates=body.gps_coordinates,
        map_pin=body.map_pin,

        owner_wallet=body.owner_wallet.lower(),
        owner_full_name=body.owner_full_name,
        owner_id_hash=owner_id_hash,
        owner_contact=body.owner_contact,
        owner_email=body.owner_email,
        co_owners=co_owners,
        ownership_type=body.ownership_type,
        acquisition_date=body.acquisition_date,
        acquisition_mode=body.acquisition_mode,
        previous_owner=body.previous_owner,
        registered_by_id=str(current_user.id),

        purchase_price=body.purchase_price,
        market_value=body.market_value,
        stamp_duty=body.stamp_duty,
        registration_fee=body.registration_fee,
        mortgage_status=body.mortgage_status,
        mortgage_bank=body.mortgage_bank,
        outstanding_dues=body.outstanding_dues,

        water_source=body.water_source,
        electricity_connection=body.electricity_connection,
        road_access=body.road_access,
        soil_type=body.soil_type,
        crop_details=body.crop_details,
        construction_available=body.construction_available,
        building_type=body.building_type,
        number_of_floors=body.number_of_floors,
        year_of_construction=body.year_of_construction,

        encumbrance_status=body.encumbrance_status,
        court_case_number=body.court_case_number,
        mutation_status=body.mutation_status,
        conversion_status=body.conversion_status,
        zoning_classification=body.zoning_classification,
    )
    await land.insert()

    await AuditLog(
        actor_id=str(current_user.id),
        actor_wallet=current_user.wallet_address,
        action="REGISTER_LAND",
        target_id=str(land.id),
        target_type="LAND",
        tx_hash=result.get("tx_hash"),
    ).insert()

    try:
        await email_service.send_registration_confirmation(
            current_user.email, current_user.full_name, body.survey_number
        )
        if current_user.phone_number:
            await sms_service.send_registration_confirmation(
                current_user.phone_number, current_user.full_name, body.survey_number
            )
    except Exception:
        pass

    return _land_out(land)


# ── Read ──────────────────────────────────────────────────────────────────────

@router.get("/", response_model=List[LandOut])
async def list_lands(
    status_filter: Optional[LandStatus] = Query(None, alias="status"),
    state: Optional[str] = None,
    district: Optional[str] = None,
    land_type: Optional[str] = None,
    skip: int = 0,
    limit: int = 50,
):
    """List all land records (public). Supports filtering by status, state, district, and land type."""
    query = LandRecord.find()
    if status_filter:
        query = LandRecord.find(LandRecord.status == status_filter)
    if state:
        query = query.find(LandRecord.state == state)
    if district:
        query = query.find(LandRecord.district == district)
    if land_type:
        query = query.find(LandRecord.land_type == land_type)
    records = await query.skip(skip).limit(limit).to_list()
    return [_land_out(r) for r in records]


@router.get("/search", response_model=List[LandOut])
async def search_lands(
    q: str = Query("", description="Search term for survey number, title, owner name, village, district"),
    status_filter: Optional[LandStatus] = Query(None, alias="status"),
    skip: int = 0,
    limit: int = 50,
):
    """
    Full-text search across land records.
    Searches survey_number, title, village, district, owner_full_name.
    """
    from beanie.operators import RegEx
    import re

    records_all = await LandRecord.find().skip(skip).limit(200).to_list()

    if not q:
        filtered = records_all
    else:
        pattern = re.compile(re.escape(q), re.IGNORECASE)
        filtered = [
            r for r in records_all
            if any([
                pattern.search(r.survey_number or ""),
                pattern.search(r.title or ""),
                pattern.search(r.village or ""),
                pattern.search(r.district or ""),
                pattern.search(r.state or ""),
                pattern.search(r.owner_full_name or ""),
                pattern.search(r.plot_number or ""),
            ])
        ]

    if status_filter:
        filtered = [r for r in filtered if r.status == status_filter]

    return [_land_out(r) for r in filtered[:limit]]



@router.get("/my", response_model=List[LandOut])
async def my_lands(current_user: Annotated[User, Depends(get_current_user)]):
    """Return all land records where the owner_wallet matches the current user."""
    if not current_user.wallet_address:
        return []
    records = await LandRecord.find(
        LandRecord.owner_wallet == current_user.wallet_address.lower()
    ).to_list()
    return [_land_out(r) for r in records]


@router.get("/{token_id}", response_model=LandOut)
async def get_land(token_id: int):
    """Fetch a single land record by on-chain token ID."""
    record = await LandRecord.find_one(LandRecord.token_id == token_id)
    if not record:
        raise HTTPException(status_code=404, detail="Land record not found")
    return _land_out(record)


@router.get("/{token_id}/images")
async def get_land_images(token_id: int):
    """Return public gateway URLs for all images of a land parcel (image gallery)."""
    record = await LandRecord.find_one(LandRecord.token_id == token_id)
    if not record:
        raise HTTPException(status_code=404, detail="Land record not found")
    return [
        {"cid": cid, "url": pinata_service.get_gateway_url(cid)}
        for cid in (record.image_cids or [])
    ]


@router.get("/{token_id}/documents")
async def get_land_documents(token_id: int):
    """Return public gateway URLs for all documents of a land parcel."""
    record = await LandRecord.find_one(LandRecord.token_id == token_id)
    if not record:
        raise HTTPException(status_code=404, detail="Land record not found")
    return [
        {"cid": cid, "url": pinata_service.get_gateway_url(cid)}
        for cid in (record.document_cids or [])
    ]


# ── Government Actions ────────────────────────────────────────────────────────

@router.post("/{token_id}/approve", response_model=LandOut)
async def approve_land(
    token_id: int,
    current_user: Annotated[User, Depends(require_role(UserRole.government, UserRole.admin))],
):
    """Approve a PENDING land registration. Government/admin only."""
    record = await LandRecord.find_one(LandRecord.token_id == token_id)
    if not record:
        raise HTTPException(status_code=404, detail="Land record not found")
    if record.status != LandStatus.PENDING:
        raise HTTPException(status_code=400, detail="Land is not in PENDING status")

    svc = bc.get_blockchain()
    try:
        result = svc.approve_land(token_id)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Blockchain error: {exc}")

    if result.get("status") != 1:
        raise HTTPException(status_code=502, detail="On-chain transaction reverted")

    record.status = LandStatus.APPROVED
    record.updated_at = datetime.now(timezone.utc)
    await record.save()

    await AuditLog(
        actor_id=str(current_user.id),
        actor_wallet=current_user.wallet_address,
        action="APPROVE_LAND",
        target_id=str(record.id),
        target_type="LAND",
        tx_hash=result.get("tx_hash"),
    ).insert()

    owner_user = await User.find_one(User.wallet_address == record.owner_wallet)
    if owner_user:
        await Notification(
            user_id=str(owner_user.id),
            title="Land Registration Approved",
            message=f"Your land (Survey: {record.survey_number}) has been approved!",
            notif_type="approval",
        ).insert()
        try:
            await email_service.send_approval_notice(
                owner_user.email, owner_user.full_name,
                record.survey_number, token_id
            )
            if owner_user.phone_number:
                await sms_service.send_approval_notice(
                    owner_user.phone_number, owner_user.full_name,
                    record.survey_number, token_id
                )
        except Exception:
            pass

    return _land_out(record)


@router.post("/{token_id}/reject", response_model=LandOut)
async def reject_land(
    token_id: int,
    body: LandActionRequest,
    current_user: Annotated[User, Depends(require_role(UserRole.government, UserRole.admin))],
):
    """Reject a PENDING land registration. Government/admin only."""
    if not body.reason:
        raise HTTPException(status_code=400, detail="Rejection reason is required")

    record = await LandRecord.find_one(LandRecord.token_id == token_id)
    if not record:
        raise HTTPException(status_code=404, detail="Land record not found")
    if record.status != LandStatus.PENDING:
        raise HTTPException(status_code=400, detail="Land is not in PENDING status")

    svc = bc.get_blockchain()
    try:
        result = svc.reject_land(token_id, body.reason)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Blockchain error: {exc}")

    if result.get("status") != 1:
        raise HTTPException(status_code=502, detail="On-chain transaction reverted")

    record.status = LandStatus.REJECTED
    record.rejection_reason = body.reason
    record.updated_at = datetime.now(timezone.utc)
    await record.save()

    await AuditLog(
        actor_id=str(current_user.id),
        action="REJECT_LAND",
        target_id=str(record.id),
        target_type="LAND",
        tx_hash=result.get("tx_hash"),
        notes=body.reason,
    ).insert()

    owner_user = await User.find_one(User.wallet_address == record.owner_wallet)
    if owner_user:
        await Notification(
            user_id=str(owner_user.id),
            title="Land Registration Rejected",
            message=f"Survey {record.survey_number} was rejected: {body.reason}",
            notif_type="rejection",
        ).insert()
        try:
            await email_service.send_rejection_notice(
                owner_user.email, owner_user.full_name,
                record.survey_number, body.reason
            )
            if owner_user.phone_number:
                await sms_service.send_rejection_notice(
                    owner_user.phone_number, owner_user.full_name,
                    record.survey_number, body.reason
                )
        except Exception:
            pass

    return _land_out(record)


@router.post("/{token_id}/flag", response_model=LandOut)
async def flag_land(
    token_id: int,
    body: LandActionRequest,
    current_user: Annotated[User, Depends(require_role(UserRole.government, UserRole.admin))],
):
    """Flag a land record as suspicious. Government/admin only."""
    if not body.reason:
        raise HTTPException(status_code=400, detail="Flag reason is required")

    record = await LandRecord.find_one(LandRecord.token_id == token_id)
    if not record:
        raise HTTPException(status_code=404, detail="Land record not found")

    svc = bc.get_blockchain()
    try:
        result = svc.flag_land(token_id, body.reason)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Blockchain error: {exc}")

    record.status = LandStatus.FLAGGED
    record.rejection_reason = body.reason
    record.updated_at = datetime.now(timezone.utc)
    await record.save()

    await AuditLog(
        actor_id=str(current_user.id),
        action="FLAG_LAND",
        target_id=str(record.id),
        target_type="LAND",
        tx_hash=result.get("tx_hash"),
        notes=body.reason,
    ).insert()

    return _land_out(record)


@router.get("/{token_id}/history")
async def land_history(token_id: int):
    """Fetch on-chain ownership history for a land parcel."""
    svc = bc.get_blockchain()
    try:
        history = svc.registry.functions.getLandHistory(token_id).call()
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Blockchain error: {exc}")
    return [
        {
            "previousOwner": h[0],
            "newOwner":      h[1],
            "timestamp":     h[2],
            "recordType":    h[3],
        }
        for h in history
    ]

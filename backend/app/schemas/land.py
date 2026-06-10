"""
Pydantic schemas for Land registration API.
All new fields from the extended LandRecord model are included.
"""
from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field

from app.models.land import (
    AcquisitionMode,
    BuildingType,
    ConversionStatus,
    CoOwner,
    EncumbranceStatus,
    LandStatus,
    LandType,
    MeasurementUnit,
    MortgageStatus,
    MutationStatus,
    OwnershipType,
    ZoningClassification,
)


# ── Requests ──────────────────────────────────────────────────────────────────

class LandRegisterRequest(BaseModel):
    # Required core fields (mirrored on-chain)
    survey_number:   str   = Field(..., min_length=1, description="Unique survey number")
    land_type:       str   = Field(..., description="Agricultural|Residential|Commercial|Industrial")
    state:           str
    district:        str
    taluk:           str
    village:         str
    owner_wallet:    str   = Field(..., description="Wallet address of the land owner")

    # Area — caller provides value + unit; backend normalises to sqft
    total_area:       float = Field(..., gt=0, description="Area value as entered")
    measurement_unit: str   = Field(MeasurementUnit.sqft, description="Unit of total_area")

    # Documents & Images — list of Pinata CIDs already uploaded
    document_cids:   List[str] = Field(default_factory=list, description="List of Pinata CIDs for legal docs")
    image_cids:      List[str] = Field(default_factory=list, description="List of Pinata CIDs for images")

    # Basic land info
    plot_number:     Optional[str]   = None
    title:           Optional[str]   = None
    land_shape:      Optional[str]   = None

    # Location & map
    gps_coordinates: str = Field("", description="JSON polygon boundary string")
    map_pin:         Optional[str]   = None   # JSON {"lat": ..., "lng": ...}
    full_address:    Optional[str]   = None
    pincode:         Optional[str]   = None
    landmark:        Optional[str]   = None
    municipality:    Optional[str]   = None

    # Ownership
    owner_full_name:  Optional[str]  = None
    owner_national_id: Optional[str] = Field(None, description="Will be SHA-256 hashed before storage")
    owner_contact:    Optional[str]  = None
    owner_email:      Optional[str]  = None
    co_owners:        List[CoOwner]  = Field(default_factory=list)
    ownership_type:   str            = OwnershipType.sole
    acquisition_date: Optional[str]  = None
    acquisition_mode: Optional[str]  = None
    previous_owner:   Optional[str]  = None

    # Financial
    purchase_price:   Optional[float] = None
    market_value:     Optional[float] = None
    stamp_duty:       Optional[float] = None
    registration_fee: Optional[float] = None
    mortgage_status:  str             = MortgageStatus.none_
    mortgage_bank:    Optional[str]   = None
    outstanding_dues: Optional[float] = None

    # Physical features
    water_source:           bool = False
    electricity_connection: bool = False
    road_access:            bool = False
    soil_type:              Optional[str] = None
    crop_details:           Optional[str] = None
    construction_available: bool = False
    building_type:          str  = BuildingType.none_
    number_of_floors:       Optional[int] = None
    year_of_construction:   Optional[int] = None

    # Legal & verification
    encumbrance_status:    str           = EncumbranceStatus.clear
    court_case_number:     Optional[str] = None
    mutation_status:       str           = MutationStatus.not_required
    conversion_status:     str           = ConversionStatus.not_converted
    zoning_classification: str           = ZoningClassification.residential


class LandActionRequest(BaseModel):
    reason: Optional[str] = Field(None, description="Required for reject/flag actions")


# ── Response ──────────────────────────────────────────────────────────────────

class CoOwnerOut(BaseModel):
    full_name:    str
    id_hash:      Optional[str] = None
    contact:      Optional[str] = None
    share_percent: Optional[float] = None

    model_config = {"from_attributes": True}


class LandOut(BaseModel):
    id:              str
    token_id:        Optional[int]
    tx_hash:         Optional[str]
    token_uri_cid:   Optional[str]

    # Documents & Images
    document_cids:   List[str]
    image_cids:      List[str]
    ipfs_doc_hash:   str
    ipfs_image_hash: str

    # Basic
    survey_number:    str
    plot_number:      Optional[str]
    title:            Optional[str]
    land_type:        str
    total_area:       Optional[float]
    measurement_unit: str
    area_sqft:        float
    land_shape:       Optional[str]

    # Location
    state:           str
    district:        str
    taluk:           str
    village:         str
    full_address:    Optional[str]
    pincode:         Optional[str]
    landmark:        Optional[str]
    municipality:    Optional[str]
    gps_coordinates: str
    map_pin:         Optional[str]

    # Ownership
    owner_wallet:     str
    owner_full_name:  Optional[str]
    owner_id_hash:    Optional[str]
    owner_contact:    Optional[str]
    owner_email:      Optional[str]
    co_owners:        List[CoOwnerOut]
    ownership_type:   str
    acquisition_date: Optional[str]
    acquisition_mode: Optional[str]
    previous_owner:   Optional[str]

    # Financial
    purchase_price:   Optional[float]
    market_value:     Optional[float]
    stamp_duty:       Optional[float]
    registration_fee: Optional[float]
    mortgage_status:  str
    mortgage_bank:    Optional[str]
    outstanding_dues: Optional[float]

    # Physical
    water_source:           bool
    electricity_connection: bool
    road_access:            bool
    soil_type:              Optional[str]
    crop_details:           Optional[str]
    construction_available: bool
    building_type:          str
    number_of_floors:       Optional[int]
    year_of_construction:   Optional[int]

    # Legal
    encumbrance_status:    str
    court_case_number:     Optional[str]
    mutation_status:       str
    conversion_status:     str
    zoning_classification: str

    # Status
    status:           LandStatus
    rejection_reason: Optional[str]

    registered_at:   datetime

    model_config = {"from_attributes": True}

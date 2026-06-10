"""
LandRecord Beanie document — mirrors on-chain NFT state in MongoDB for fast queries.
Extended with comprehensive land data: documents, location, ownership, financials,
physical features, and legal/verification fields.
"""
import hashlib
from datetime import date, datetime, timezone
from enum import Enum
from typing import List, Optional

from beanie import Document, Indexed
from pydantic import BaseModel, Field


# ── Enums ─────────────────────────────────────────────────────────────────────

class LandStatus(str, Enum):
    PENDING  = "PENDING"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    FLAGGED  = "FLAGGED"


class LandType(str, Enum):
    agricultural = "Agricultural"
    residential  = "Residential"
    commercial   = "Commercial"
    industrial   = "Industrial"


class MeasurementUnit(str, Enum):
    sqft  = "sqft"
    sqm   = "sqm"
    acres = "acres"
    cents = "cents"
    guntas = "guntas"
    hectares = "hectares"


class OwnershipType(str, Enum):
    sole       = "Sole"
    joint      = "Joint"
    ancestral  = "Ancestral"
    leasehold  = "Leasehold"
    government = "Government"


class AcquisitionMode(str, Enum):
    purchase    = "Purchase"
    inheritance = "Inheritance"
    gift        = "Gift"
    partition   = "Partition"
    auction     = "Auction"
    court_order = "Court Order"


class MortgageStatus(str, Enum):
    none_       = "None"
    mortgaged   = "Mortgaged"
    discharged  = "Discharged"


class EncumbranceStatus(str, Enum):
    clear      = "Clear"
    encumbered = "Encumbered"


class MutationStatus(str, Enum):
    pending   = "Pending"
    completed = "Completed"
    not_required = "Not Required"


class ConversionStatus(str, Enum):
    not_converted = "Not Converted"
    converted     = "Converted"
    applied       = "Applied"


class ZoningClassification(str, Enum):
    residential = "Residential Zone"
    commercial  = "Commercial Zone"
    industrial  = "Industrial Zone"
    agricultural = "Agricultural Zone"
    green_belt  = "Green Belt"
    mixed_use   = "Mixed Use"


class BuildingType(str, Enum):
    house        = "House"
    apartment    = "Apartment"
    villa        = "Villa"
    commercial   = "Commercial Building"
    warehouse    = "Warehouse"
    none_        = "None"


# ── Embedded sub-models ───────────────────────────────────────────────────────

class CoOwner(BaseModel):
    full_name:    str
    id_hash:      Optional[str] = None   # SHA-256 of Aadhaar / national ID
    contact:      Optional[str] = None
    share_percent: Optional[float] = None


# ── LandRecord Document ───────────────────────────────────────────────────────

class LandRecord(Document):
    # ── On-chain identity ─────────────────────────────────────────────────────
    token_id:       Optional[int] = None
    tx_hash:        Optional[str] = None
    token_uri_cid:  Optional[str] = None   # CID of the full metadata JSON on IPFS

    # ── 1. Document & Image Management ────────────────────────────────────────
    document_cids:   List[str] = Field(default_factory=list)
    # ^ Multiple PDFs: sale deed, patta, khata, NOC, etc.
    image_cids:      List[str] = Field(default_factory=list)
    # ^ Multiple images: jpg / png / webp
    ipfs_doc_hash:   str = ""   # kept for backward compatibility (first doc CID)
    ipfs_image_hash: str = ""   # kept for backward compatibility (first image CID)

    # ── 2. Basic Land Information ──────────────────────────────────────────────
    survey_number:    Indexed(str, unique=True)   # type: ignore[valid-type]
    plot_number:      Optional[str] = None
    title:            Optional[str] = None        # "Property Name / Land Title"
    land_type:        str = ""                    # LandType enum value
    area_sqft:        float = 0.0                 # normalized to sqft internally
    total_area:       Optional[float] = None      # value as entered by user
    measurement_unit: str = MeasurementUnit.sqft
    land_shape:       Optional[str] = None        # "Rectangular", "Irregular", etc.

    # ── 3. Location & Map Features ────────────────────────────────────────────
    state:           str = ""
    district:        str = ""
    taluk:           str = ""
    village:         str = ""
    full_address:    Optional[str] = None
    pincode:         Optional[str] = None
    landmark:        Optional[str] = None
    municipality:    Optional[str] = None         # Municipality / Panchayat
    gps_coordinates: str = ""                     # JSON polygon boundary string
    map_pin:         Optional[str] = None         # JSON: {"lat": ..., "lng": ...}

    # ── 4. Ownership Details ──────────────────────────────────────────────────
    owner_wallet:      str = ""
    owner_full_name:   Optional[str] = None
    owner_id_hash:     Optional[str] = None       # SHA-256 of Aadhaar / national ID
    owner_contact:     Optional[str] = None
    owner_email:       Optional[str] = None
    co_owners:         List[CoOwner] = Field(default_factory=list)
    ownership_type:    str = OwnershipType.sole
    acquisition_date:  Optional[str] = None       # ISO date string
    acquisition_mode:  Optional[str] = None
    previous_owner:    Optional[str] = None
    registered_by_id:  Optional[str] = None       # User._id who submitted

    # ── 5. Financial Details ──────────────────────────────────────────────────
    purchase_price:    Optional[float] = None     # INR
    market_value:      Optional[float] = None     # Circle rate / market value
    stamp_duty:        Optional[float] = None
    registration_fee:  Optional[float] = None
    mortgage_status:   str = MortgageStatus.none_
    mortgage_bank:     Optional[str] = None
    outstanding_dues:  Optional[float] = None

    # ── 6. Physical Land Features ─────────────────────────────────────────────
    water_source:           bool = False
    electricity_connection: bool = False
    road_access:            bool = False
    soil_type:              Optional[str] = None   # "Alluvial", "Black Cotton", etc.
    crop_details:           Optional[str] = None
    construction_available: bool = False
    building_type:          str = BuildingType.none_
    number_of_floors:       Optional[int] = None
    year_of_construction:   Optional[int] = None

    # ── 7. Legal & Verification Features ─────────────────────────────────────
    encumbrance_status:   str = EncumbranceStatus.clear
    court_case_number:    Optional[str] = None
    mutation_status:      str = MutationStatus.not_required
    conversion_status:    str = ConversionStatus.not_converted
    zoning_classification: str = ZoningClassification.residential

    # ── Status ────────────────────────────────────────────────────────────────
    status:           LandStatus = LandStatus.PENDING
    rejection_reason: Optional[str] = None

    # ── Timestamps ────────────────────────────────────────────────────────────
    registered_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at:    datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    class Settings:
        name = "land_records"
        indexes = [
            "token_id", "owner_wallet", "status",
            "survey_number", "state", "district", "land_type",
        ]

    # ── Helpers ───────────────────────────────────────────────────────────────

    @staticmethod
    def hash_id(national_id: str) -> str:
        """Return a SHA-256 hex digest of a national ID (Aadhaar, PAN, etc.)."""
        return hashlib.sha256(national_id.strip().encode()).hexdigest()

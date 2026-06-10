"""
Reports routes — export land records and audit logs as CSV / JSON.
Accessible by admin and auditor roles.
"""
import csv
import io
from datetime import datetime, timezone
from typing import Annotated, List, Optional

from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse

from app.api.dependencies import require_role
from app.models.actions import AuditLog
from app.models.land import LandRecord, LandStatus
from app.models.user import User, UserRole

router = APIRouter(prefix="/reports", tags=["Reports"])


# ── Land records CSV ──────────────────────────────────────────────────────────

@router.get(
    "/lands.csv",
    response_class=StreamingResponse,
    dependencies=[Depends(require_role(UserRole.admin, UserRole.auditor, UserRole.government))],
    summary="Export all land records as CSV",
)
async def export_lands_csv(
    status_filter: Optional[LandStatus] = Query(None, alias="status"),
    state: Optional[str] = None,
    district: Optional[str] = None,
):
    """
    Download all land records as a CSV file.
    Filterable by status, state, and district.
    Admin / auditor / government roles only.
    """
    query = LandRecord.find()
    if status_filter:
        query = LandRecord.find(LandRecord.status == status_filter)
    if state:
        query = query.find(LandRecord.state == state)
    if district:
        query = query.find(LandRecord.district == district)

    records = await query.to_list()

    output = io.StringIO()
    writer = csv.writer(output)

    # Header
    writer.writerow([
        "token_id", "survey_number", "plot_number", "title", "land_type",
        "total_area", "measurement_unit", "area_sqft",
        "state", "district", "taluk", "village", "pincode",
        "owner_wallet", "owner_full_name", "owner_email",
        "ownership_type", "acquisition_date", "acquisition_mode",
        "purchase_price", "market_value", "stamp_duty", "registration_fee",
        "mortgage_status", "mortgage_bank",
        "water_source", "electricity_connection", "road_access",
        "encumbrance_status", "mutation_status", "zoning_classification",
        "status", "registered_at", "tx_hash",
    ])

    for rec in records:
        writer.writerow([
            rec.token_id, rec.survey_number, rec.plot_number, rec.title, rec.land_type,
            rec.total_area, rec.measurement_unit, rec.area_sqft,
            rec.state, rec.district, rec.taluk, rec.village, rec.pincode,
            rec.owner_wallet, rec.owner_full_name, rec.owner_email,
            rec.ownership_type, rec.acquisition_date, rec.acquisition_mode,
            rec.purchase_price, rec.market_value, rec.stamp_duty, rec.registration_fee,
            rec.mortgage_status, rec.mortgage_bank,
            rec.water_source, rec.electricity_connection, rec.road_access,
            rec.encumbrance_status, rec.mutation_status, rec.zoning_classification,
            rec.status, rec.registered_at.isoformat() if rec.registered_at else "",
            rec.tx_hash,
        ])

    output.seek(0)
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    filename = f"land_records_{timestamp}.csv"

    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


# ── Audit log CSV ─────────────────────────────────────────────────────────────

@router.get(
    "/audit-logs.csv",
    response_class=StreamingResponse,
    dependencies=[Depends(require_role(UserRole.admin, UserRole.auditor))],
    summary="Export audit logs as CSV",
)
async def export_audit_logs_csv(
    action: Optional[str] = None,
    target_type: Optional[str] = None,
    limit: int = Query(500, le=5000),
):
    """
    Download audit logs as a CSV file (newest first).
    Admin / auditor roles only.
    """
    query = AuditLog.find()
    if action:
        query = AuditLog.find(AuditLog.action == action)
    if target_type:
        query = query.find(AuditLog.target_type == target_type)

    logs = await query.sort(-AuditLog.created_at).limit(limit).to_list()

    output = io.StringIO()
    writer = csv.writer(output)

    writer.writerow([
        "id", "actor_id", "actor_wallet", "action",
        "target_id", "target_type", "tx_hash", "notes", "created_at",
    ])

    for log in logs:
        writer.writerow([
            str(log.id), log.actor_id, log.actor_wallet, log.action,
            log.target_id, log.target_type, log.tx_hash, log.notes,
            log.created_at.isoformat(),
        ])

    output.seek(0)
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    filename = f"audit_logs_{timestamp}.csv"

    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


# ── Summary statistics JSON ───────────────────────────────────────────────────

@router.get(
    "/summary",
    dependencies=[Depends(require_role(UserRole.admin, UserRole.auditor, UserRole.government))],
    summary="JSON summary statistics",
)
async def get_summary_stats():
    """
    Returns a JSON summary of land counts by state + district, land type breakdown,
    and user role breakdown. Useful for dashboard charts.
    """
    all_lands = await LandRecord.find_all().to_list()

    # Group by state
    by_state: dict = {}
    by_land_type: dict = {}
    by_status: dict = {}

    for rec in all_lands:
        by_state[rec.state] = by_state.get(rec.state, 0) + 1
        by_land_type[rec.land_type] = by_land_type.get(rec.land_type, 0) + 1
        by_status[rec.status] = by_status.get(rec.status, 0) + 1

    all_users = await User.find_all().to_list()
    by_role: dict = {}
    for u in all_users:
        by_role[u.role] = by_role.get(u.role, 0) + 1

    return {
        "total_lands": len(all_lands),
        "by_status": by_status,
        "by_state": by_state,
        "by_land_type": by_land_type,
        "total_users": len(all_users),
        "by_role": by_role,
        "generated_at": datetime.now(timezone.utc).isoformat(),
    }

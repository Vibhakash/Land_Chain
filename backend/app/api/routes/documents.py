"""
Document / image upload routes — uploads files to Pinata IPFS and returns the CIDs.
Supports single-file and batch multi-file uploads.
"""
from typing import List

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from pydantic import BaseModel

from app.api.dependencies import get_current_user
from app.models.user import User
from app.services import pinata_service

router = APIRouter(prefix="/documents", tags=["Documents"])

_MAX_FILE_SIZE = 50 * 1024 * 1024   # 50 MB per file


class UploadResponse(BaseModel):
    cid:         str
    gateway_url: str
    filename:    str


class BatchUploadResponse(BaseModel):
    uploaded: List[UploadResponse]
    failed:   List[str]


# ── Single-file upload ────────────────────────────────────────────────────────

@router.post("/upload", response_model=UploadResponse)
async def upload_document(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
):
    """
    Upload a single file (image, PDF, etc.) to Pinata IPFS.
    Returns the IPFS CID and a public gateway URL.
    """
    contents = await file.read()
    if len(contents) > _MAX_FILE_SIZE:
        raise HTTPException(status_code=413, detail="File too large (max 50 MB)")

    try:
        cid = await pinata_service.upload_file(
            file_bytes=contents,
            filename=file.filename or "upload",
            content_type=file.content_type or "application/octet-stream",
        )
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"IPFS upload failed: {exc}")

    return UploadResponse(
        cid=cid,
        gateway_url=pinata_service.get_gateway_url(cid),
        filename=file.filename or "upload",
    )


# ── Batch multi-file upload ───────────────────────────────────────────────────

@router.post("/upload-batch", response_model=BatchUploadResponse)
async def upload_documents_batch(
    files: List[UploadFile] = File(...),
    current_user: User = Depends(get_current_user),
):
    """
    Upload multiple files to Pinata IPFS in one request.
    Returns a list of successfully uploaded CIDs and a list of any failures.

    Use this endpoint to upload all land images and legal documents at once.
    Pass the returned CIDs directly to the land registration endpoint as
    ``image_cids`` and ``document_cids``.
    """
    if len(files) > 20:
        raise HTTPException(status_code=400, detail="Maximum 20 files per batch")

    uploaded: List[UploadResponse] = []
    failed:   List[str]            = []

    for file in files:
        try:
            contents = await file.read()
            if len(contents) > _MAX_FILE_SIZE:
                failed.append(f"{file.filename}: too large (max 50 MB)")
                continue
            cid = await pinata_service.upload_file(
                file_bytes=contents,
                filename=file.filename or "upload",
                content_type=file.content_type or "application/octet-stream",
            )
            uploaded.append(UploadResponse(
                cid=cid,
                gateway_url=pinata_service.get_gateway_url(cid),
                filename=file.filename or "upload",
            ))
        except Exception as exc:
            failed.append(f"{file.filename}: {exc}")

    return BatchUploadResponse(uploaded=uploaded, failed=failed)

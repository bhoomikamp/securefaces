import asyncio
import logging

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import get_db
from app.core.security import get_current_user
from app.models.schemas import DetectionResponse, BulkDetectionResponse, DetectionStats
from app.services.detection_service import (
    create_detection_record,
    process_detection,
    get_detections_for_user,
    get_user_stats,
    resolve_media_type,
)

logger = logging.getLogger(__name__)
router = APIRouter()

MAX_BYTES = settings.MAX_FILE_SIZE_MB * 1024 * 1024


@router.post("/upload", response_model=DetectionResponse, status_code=status.HTTP_202_ACCEPTED)
async def upload_single(
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    """Upload a single video or audio file for deepfake detection."""
    try:
        media_type = resolve_media_type(file.content_type or "")
    except ValueError as exc:
        raise HTTPException(status_code=415, detail=str(exc))

    file_bytes = await file.read()
    if len(file_bytes) > MAX_BYTES:
        raise HTTPException(
            status_code=413,
            detail=f"File exceeds maximum allowed size of {settings.MAX_FILE_SIZE_MB} MB",
        )

    record = await create_detection_record(
        db,
        user_id=current_user.id,
        filename=file.filename or "upload",
        media_type=media_type,
        file_size_bytes=len(file_bytes),
    )

    # Fire-and-forget inference (non-blocking)
    asyncio.create_task(process_detection(db, record.id, file_bytes))

    return record


@router.post("/bulk-upload", response_model=BulkDetectionResponse, status_code=status.HTTP_202_ACCEPTED)
async def upload_bulk(
    files: list[UploadFile] = File(...),
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    """
    Upload up to MAX_BATCH_SIZE files in a single request.
    All detections run concurrently.
    """
    if len(files) > settings.MAX_BATCH_SIZE:
        raise HTTPException(
            status_code=400,
            detail=f"Batch size exceeds limit of {settings.MAX_BATCH_SIZE} files",
        )

    records = []
    tasks = []

    for file in files:
        try:
            media_type = resolve_media_type(file.content_type or "")
        except ValueError as exc:
            raise HTTPException(status_code=415, detail=f"{file.filename}: {exc}")

        file_bytes = await file.read()
        if len(file_bytes) > MAX_BYTES:
            raise HTTPException(
                status_code=413,
                detail=f"{file.filename} exceeds {settings.MAX_FILE_SIZE_MB} MB limit",
            )

        record = await create_detection_record(
            db,
            user_id=current_user.id,
            filename=file.filename or "upload",
            media_type=media_type,
            file_size_bytes=len(file_bytes),
        )
        records.append(record)
        tasks.append(asyncio.create_task(process_detection(db, record.id, file_bytes)))

    logger.info(f"Bulk upload: submitted {len(records)} files for user {current_user.id}")
    return {"submitted": len(records), "detections": records}


@router.get("/", response_model=list[DetectionResponse])
async def list_detections(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    """Paginated list of the current user's detection results."""
    return await get_detections_for_user(db, current_user.id, limit=limit, offset=offset)


@router.get("/stats", response_model=DetectionStats)
async def detection_stats(
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    """Aggregate statistics for the current user's detections."""
    return await get_user_stats(db, current_user.id)

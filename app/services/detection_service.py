import logging
from datetime import datetime, timezone

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.models.detection import Detection, DetectionStatus, MediaType
from app.services.inference_service import run_deepfake_inference

logger = logging.getLogger(__name__)

ALLOWED_VIDEO_TYPES = {"video/mp4", "video/avi", "video/mov", "video/quicktime", "video/x-matroska"}
ALLOWED_AUDIO_TYPES = {"audio/mpeg", "audio/wav", "audio/x-wav", "audio/ogg", "audio/mp4"}


def resolve_media_type(content_type: str) -> MediaType:
    if content_type in ALLOWED_VIDEO_TYPES:
        return MediaType.VIDEO
    if content_type in ALLOWED_AUDIO_TYPES:
        return MediaType.AUDIO
    raise ValueError(f"Unsupported media type: {content_type}")


async def create_detection_record(
    db: AsyncSession,
    user_id: int,
    filename: str,
    media_type: MediaType,
    file_size_bytes: int,
) -> Detection:
    record = Detection(
        user_id=user_id,
        filename=filename,
        media_type=media_type,
        file_size_bytes=file_size_bytes,
        status=DetectionStatus.PENDING,
    )
    db.add(record)
    await db.commit()
    await db.refresh(record)
    return record


async def process_detection(db: AsyncSession, detection_id: int, file_bytes: bytes):
    """Run inference and persist result."""
    result = await db.execute(select(Detection).where(Detection.id == detection_id))
    detection = result.scalar_one_or_none()
    if not detection:
        logger.error(f"Detection {detection_id} not found for processing")
        return

    detection.status = DetectionStatus.PROCESSING
    await db.commit()

    try:
        inference = await run_deepfake_inference(file_bytes, detection.media_type.value)
        detection.deepfake_score = inference["deepfake_score"]
        detection.is_deepfake = inference["is_deepfake"]
        detection.model_version = inference["model_version"]
        detection.inference_latency_ms = inference["inference_latency_ms"]
        detection.status = DetectionStatus.COMPLETED
        detection.completed_at = datetime.now(timezone.utc)
    except Exception as exc:
        logger.error(f"Inference failed for detection {detection_id}: {exc}", exc_info=True)
        detection.status = DetectionStatus.FAILED
        detection.error_message = str(exc)

    await db.commit()
    await db.refresh(detection)
    return detection


async def get_detections_for_user(
    db: AsyncSession, user_id: int, limit: int = 50, offset: int = 0
) -> list[Detection]:
    result = await db.execute(
        select(Detection)
        .where(Detection.user_id == user_id)
        .order_by(Detection.created_at.desc())
        .limit(limit)
        .offset(offset)
    )
    return list(result.scalars().all())


async def get_user_stats(db: AsyncSession, user_id: int) -> dict:
    rows = await db.execute(
        select(
            func.count(Detection.id).label("total"),
            func.sum(
                (Detection.status == DetectionStatus.COMPLETED).cast(int)
            ).label("completed"),
            func.sum(
                (Detection.is_deepfake == True).cast(int)  # noqa: E712
            ).label("deepfakes_found"),
            func.avg(Detection.deepfake_score).label("avg_score"),
            func.avg(Detection.inference_latency_ms).label("avg_latency_ms"),
        ).where(Detection.user_id == user_id)
    )
    row = rows.one()
    return {
        "total": row.total or 0,
        "completed": row.completed or 0,
        "deepfakes_found": row.deepfakes_found or 0,
        "avg_score": round(float(row.avg_score), 4) if row.avg_score else None,
        "avg_latency_ms": round(float(row.avg_latency_ms), 2) if row.avg_latency_ms else None,
    }

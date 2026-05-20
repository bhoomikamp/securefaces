import pytest

from app.services.detection_service import resolve_media_type
from app.models.detection import MediaType


def test_resolve_media_type_video():
    assert resolve_media_type("video/mp4") == MediaType.VIDEO


def test_resolve_media_type_audio():
    assert resolve_media_type("audio/mpeg") == MediaType.AUDIO


def test_resolve_media_type_unsupported():
    with pytest.raises(ValueError, match="Unsupported media type"):
        resolve_media_type("application/pdf")


@pytest.mark.asyncio
async def test_run_inference_returns_expected_keys():
    from app.services.inference_service import run_deepfake_inference

    result = await run_deepfake_inference(b"\x00" * 128, "video")

    assert "deepfake_score" in result
    assert "is_deepfake" in result
    assert "model_version" in result
    assert "inference_latency_ms" in result
    assert 0.0 <= result["deepfake_score"] <= 1.0
    assert isinstance(result["is_deepfake"], bool)


@pytest.mark.asyncio
async def test_inference_score_is_reproducible():
    from app.services.inference_service import run_deepfake_inference

    payload = b"\xAB\xCD" * 64
    r1 = await run_deepfake_inference(payload, "audio")
    r2 = await run_deepfake_inference(payload, "audio")
    assert r1["deepfake_score"] == r2["deepfake_score"]

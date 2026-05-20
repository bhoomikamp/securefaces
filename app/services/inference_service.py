"""
Deepfake inference service.

In production, replace _run_model() with your actual CNN/RNN model loading
and inference logic (e.g. loading a TensorFlow SavedModel or PyTorch checkpoint).
"""

import asyncio
import logging
import random
import time

logger = logging.getLogger(__name__)

MODEL_VERSION = "v1.2.0"


async def run_deepfake_inference(file_bytes: bytes, media_type: str) -> dict:
    """
    Run deepfake detection on raw media bytes.

    Returns:
        {
            "deepfake_score": float,   # 0.0 = real, 1.0 = deepfake
            "is_deepfake": bool,
            "model_version": str,
            "inference_latency_ms": float,
        }
    """
    start = time.perf_counter()

    # Offload blocking CPU work to thread pool
    score = await asyncio.get_event_loop().run_in_executor(
        None, _run_model, file_bytes, media_type
    )

    latency_ms = round((time.perf_counter() - start) * 1000, 2)
    threshold = 0.5

    logger.info(
        f"Inference complete | media_type={media_type} score={score:.4f} "
        f"latency_ms={latency_ms} model={MODEL_VERSION}"
    )

    return {
        "deepfake_score": round(score, 4),
        "is_deepfake": score >= threshold,
        "model_version": MODEL_VERSION,
        "inference_latency_ms": latency_ms,
    }


def _run_model(file_bytes: bytes, media_type: str) -> float:
    """
    Stub: replace with real model inference.

    Example production implementation:
        import tensorflow as tf
        model = tf.saved_model.load("models/deepfake_detector")
        tensor = preprocess(file_bytes, media_type)
        return float(model(tensor)["output_0"])
    """
    # Simulate variable inference time (50–300ms)
    time.sleep(random.uniform(0.05, 0.3))

    # Return a pseudo-random score seeded on file content for reproducibility
    seed = sum(file_bytes[:64]) if file_bytes else 0
    rng = random.Random(seed)
    return rng.random()

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, EmailStr, field_validator


# ── User schemas ─────────────────────────────────────────────────────────────

class UserCreate(BaseModel):
    email: EmailStr
    username: str
    password: str

    @field_validator("username")
    @classmethod
    def username_alphanumeric(cls, v: str) -> str:
        if not v.isalnum():
            raise ValueError("Username must be alphanumeric")
        return v


class UserResponse(BaseModel):
    id: int
    email: str
    username: str
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


# ── Detection schemas ─────────────────────────────────────────────────────────

class DetectionResponse(BaseModel):
    id: int
    filename: str
    media_type: str
    file_size_bytes: int
    status: str
    deepfake_score: Optional[float] = None
    is_deepfake: Optional[bool] = None
    model_version: Optional[str] = None
    inference_latency_ms: Optional[float] = None
    error_message: Optional[str] = None
    created_at: datetime
    completed_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class BulkDetectionResponse(BaseModel):
    submitted: int
    detections: list[DetectionResponse]


class DetectionStats(BaseModel):
    total: int
    completed: int
    deepfakes_found: int
    avg_score: Optional[float]
    avg_latency_ms: Optional[float]

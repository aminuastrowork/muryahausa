from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.core.storage import MIME_TO_EXT
from app.models.enums import (
    AgeGroup,
    ClipStatus,
    ConsentTier,
    Dialect,
    Domain,
    VoteDecision,
)


class HealthResponse(BaseModel):
    status: str
    database: str
    storage: str


class RegisterRequest(BaseModel):
    handle: str = Field(..., min_length=2, max_length=64, pattern=r"^[a-zA-Z0-9_.\-]+$")
    password: str = Field(..., min_length=6, max_length=128)
    dialect: Dialect
    age_group: AgeGroup
    consent_tier: ConsentTier = ConsentTier.OPEN_CC


class LoginRequest(BaseModel):
    handle: str = Field(..., min_length=2, max_length=64)
    password: str = Field(..., min_length=1, max_length=128)


class ProfileUpdateRequest(BaseModel):
    dialect: Dialect | None = None
    age_group: AgeGroup | None = None
    consent_tier: ConsentTier | None = None


class OnboardRequest(BaseModel):
    handle: str = Field(..., min_length=2, max_length=64, pattern=r"^[a-zA-Z0-9_.\-]+$")
    password: str | None = Field(default=None, min_length=6, max_length=128)
    dialect: Dialect
    age_group: AgeGroup
    consent_tier: ConsentTier = ConsentTier.OPEN_CC


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    handle: str
    dialect: Dialect
    age_group: AgeGroup
    consent_tier: ConsentTier
    points: int
    created_at: datetime


class AuthTokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


class PromptResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    text: str
    dialect: Dialect
    domain: Domain


class ClipPresignRequest(BaseModel):
    prompt_id: UUID
    dialect: Dialect
    consent_tier: ConsentTier
    content_type: str = "audio/webm"

    @field_validator("content_type")
    @classmethod
    def validate_content_type(cls, value: str) -> str:
        normalized = value.strip().lower()
        if normalized not in MIME_TO_EXT:
            allowed = ", ".join(sorted(MIME_TO_EXT.keys()))
            raise ValueError(f"Unsupported audio content_type '{value}'. Allowed: {allowed}")
        return normalized


class ClipPresignResponse(BaseModel):
    clip_id: UUID
    object_key: str
    upload_url: str
    expires_in: int
    status: ClipStatus


class ClipCompleteRequest(BaseModel):
    duration_sec: float = Field(..., ge=0.3, le=60.0)


class AudioClipResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    prompt_id: UUID
    user_id: UUID
    object_key: str
    content_type: str
    dialect: Dialect
    domain: Domain
    consent_tier: ConsentTier
    duration_sec: float | None
    status: ClipStatus
    approve_count: int
    reject_count: int
    created_at: datetime


class ValidateClipItem(BaseModel):
    clip_id: UUID
    prompt_id: UUID
    prompt_text: str
    dialect: Dialect
    domain: Domain
    duration_sec: float | None
    audio_url: str
    approve_count: int
    reject_count: int


class VoteRequest(BaseModel):
    decision: VoteDecision
    reason: str | None = Field(default=None, max_length=255)


class VoteResponse(BaseModel):
    clip_id: UUID
    status: ClipStatus
    approve_count: int
    reject_count: int
    consensus_reached: bool


class LeaderboardEntry(BaseModel):
    rank: int
    user_id: UUID
    handle: str
    dialect: Dialect
    points: int
    submitted_clips: int
    validated_clips: int
    votes_cast: int


class TranscribeRequest(BaseModel):
    dialect: Dialect = Dialect.KANO
    audio_base64: str | None = None


class TranscribeResponse(BaseModel):
    text: str
    dialect: Dialect
    model: str
    confidence: float


class SynthesizeRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=500)
    dialect: Dialect = Dialect.KANO


class SynthesizeResponse(BaseModel):
    audio_base64: str
    content_type: str
    dialect: Dialect
    model: str

from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.core.db import get_db
from app.core.security import get_current_user
from app.core.storage import StorageBackend, build_clip_object_key, get_storage
from app.models import AudioClip, ClipStatus, Dialect, Prompt, User, ValidationVote
from app.schemas.v1 import (
    AudioClipResponse,
    ClipCompleteRequest,
    ClipPresignRequest,
    ClipPresignResponse,
    ValidateClipItem,
    VoteRequest,
    VoteResponse,
)
from app.services.consensus import apply_validation_vote

router = APIRouter(prefix="/clips", tags=["clips"])


@router.post("/presign", response_model=ClipPresignResponse, status_code=status.HTTP_201_CREATED)
async def presign_clip_upload(
    payload: ClipPresignRequest,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
    storage: StorageBackend = Depends(get_storage),
    settings: Settings = Depends(get_settings),
) -> ClipPresignResponse:
    prompt = await session.scalar(select(Prompt).where(Prompt.id == payload.prompt_id))
    if prompt is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Prompt not found")

    clip_id = uuid4()
    object_key = build_clip_object_key(payload.dialect.value, clip_id, payload.content_type)
    upload_url = storage.generate_presigned_put(object_key, payload.content_type)

    clip = AudioClip(
        id=clip_id,
        prompt_id=prompt.id,
        user_id=current_user.id,
        object_key=object_key,
        content_type=payload.content_type,
        dialect=payload.dialect,
        domain=prompt.domain,
        consent_tier=payload.consent_tier,
        status=ClipStatus.PENDING_UPLOAD,
    )
    session.add(clip)
    await session.commit()

    return ClipPresignResponse(
        clip_id=clip_id,
        object_key=object_key,
        upload_url=upload_url,
        expires_in=settings.s3_presign_ttl_seconds,
        status=ClipStatus.PENDING_UPLOAD,
    )


@router.post("/{clip_id}/complete", response_model=AudioClipResponse)
async def complete_clip_upload(
    clip_id: UUID,
    payload: ClipCompleteRequest,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
) -> AudioClip:
    clip = await session.scalar(select(AudioClip).where(AudioClip.id == clip_id))
    if clip is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Audio clip not found")

    if clip.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the clip owner can finalize upload",
        )

    if clip.status != ClipStatus.PENDING_UPLOAD:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Clip cannot be completed from status '{clip.status.value}'",
        )

    clip.duration_sec = payload.duration_sec
    clip.status = ClipStatus.PENDING_VALIDATION
    await session.commit()
    await session.refresh(clip)
    return clip


@router.get("/validate/next", response_model=ValidateClipItem)
async def get_next_clip_for_validation(
    dialect: Dialect | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
    storage: StorageBackend = Depends(get_storage),
) -> ValidateClipItem:
    voted_subq = select(ValidationVote.clip_id).where(ValidationVote.voter_id == current_user.id)

    stmt = (
        select(AudioClip, Prompt)
        .join(Prompt, Prompt.id == AudioClip.prompt_id)
        .where(
            AudioClip.status == ClipStatus.PENDING_VALIDATION,
            AudioClip.user_id != current_user.id,
            AudioClip.id.notin_(voted_subq),
        )
        .order_by(AudioClip.created_at.asc())
        .limit(1)
    )
    if dialect is not None:
        stmt = stmt.where(AudioClip.dialect == dialect)

    row = (await session.execute(stmt)).first()
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No audio clips available for validation",
        )

    clip, prompt = row
    audio_url = storage.generate_presigned_get(clip.object_key)
    return ValidateClipItem(
        clip_id=clip.id,
        prompt_id=prompt.id,
        prompt_text=prompt.text,
        dialect=clip.dialect,
        domain=clip.domain,
        duration_sec=clip.duration_sec,
        audio_url=audio_url,
        approve_count=clip.approve_count,
        reject_count=clip.reject_count,
    )


@router.post("/{clip_id}/vote", response_model=VoteResponse)
async def submit_validation_vote(
    clip_id: UUID,
    payload: VoteRequest,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> VoteResponse:
    clip, consensus_reached = await apply_validation_vote(
        session,
        clip_id=clip_id,
        voter_id=current_user.id,
        decision=payload.decision,
        reason=payload.reason,
        consensus_threshold=settings.consensus_threshold,
    )
    return VoteResponse(
        clip_id=clip.id,
        status=clip.status,
        approve_count=clip.approve_count,
        reject_count=clip.reject_count,
        consensus_reached=consensus_reached,
    )

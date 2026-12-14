from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import AudioClip, ClipStatus, User, ValidationVote, VoteDecision

POINTS_PER_VOTE = 2
POINTS_PER_VALIDATED_CLIP = 10


async def apply_validation_vote(
    session: AsyncSession,
    *,
    clip_id: UUID,
    voter_id: UUID,
    decision: VoteDecision,
    reason: str | None = None,
    consensus_threshold: int = 2,
) -> tuple[AudioClip, bool]:
    """Record a peer validation vote and resolve 2-vote consensus if reached."""
    clip = await session.scalar(select(AudioClip).where(AudioClip.id == clip_id))
    if clip is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Audio clip not found")

    voter = await session.scalar(select(User).where(User.id == voter_id))
    if voter is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Voter user not found")

    if clip.user_id == voter_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Contributors cannot validate their own recordings",
        )

    if clip.status != ClipStatus.PENDING_VALIDATION:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Clip is already finalized with status '{clip.status.value}'",
        )

    existing_vote = await session.scalar(
        select(ValidationVote).where(
            ValidationVote.clip_id == clip_id,
            ValidationVote.voter_id == voter_id,
        )
    )
    if existing_vote is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Voter has already voted on this audio clip",
        )

    vote = ValidationVote(
        clip_id=clip_id,
        voter_id=voter_id,
        decision=decision,
        reason=reason,
    )
    session.add(vote)

    if decision == VoteDecision.APPROVE:
        clip.approve_count += 1
    else:
        clip.reject_count += 1

    voter.points += POINTS_PER_VOTE

    consensus_reached = False
    if clip.approve_count >= consensus_threshold:
        clip.status = ClipStatus.VALIDATED
        consensus_reached = True
        author = await session.scalar(select(User).where(User.id == clip.user_id))
        if author is not None:
            author.points += POINTS_PER_VALIDATED_CLIP
    elif clip.reject_count >= consensus_threshold:
        clip.status = ClipStatus.REJECTED
        consensus_reached = True

    try:
        await session.commit()
    except IntegrityError as exc:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Voter has already voted on this audio clip",
        ) from exc

    await session.refresh(clip)
    return clip, consensus_reached

from fastapi import APIRouter, Depends, Query
from sqlalchemy import case, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.models import AudioClip, ClipStatus, User, ValidationVote
from app.schemas.v1 import LeaderboardEntry

router = APIRouter(prefix="/leaderboard", tags=["leaderboard"])


@router.get("", response_model=list[LeaderboardEntry])
async def get_leaderboard(
    limit: int = Query(default=20, ge=1, le=100),
    session: AsyncSession = Depends(get_db),
) -> list[LeaderboardEntry]:
    clips_subq = (
        select(
            AudioClip.user_id.label("user_id"),
            func.count(AudioClip.id).label("submitted_clips"),
            func.coalesce(
                func.sum(case((AudioClip.status == ClipStatus.VALIDATED, 1), else_=0)),
                0,
            ).label("validated_clips"),
        )
        .group_by(AudioClip.user_id)
        .subquery()
    )

    votes_subq = (
        select(
            ValidationVote.voter_id.label("user_id"),
            func.count(ValidationVote.id).label("votes_cast"),
        )
        .group_by(ValidationVote.voter_id)
        .subquery()
    )

    stmt = (
        select(
            User,
            func.coalesce(clips_subq.c.submitted_clips, 0).label("submitted_clips"),
            func.coalesce(clips_subq.c.validated_clips, 0).label("validated_clips"),
            func.coalesce(votes_subq.c.votes_cast, 0).label("votes_cast"),
        )
        .outerjoin(clips_subq, clips_subq.c.user_id == User.id)
        .outerjoin(votes_subq, votes_subq.c.user_id == User.id)
        .order_by(User.points.desc(), User.created_at.asc())
        .limit(limit)
    )

    rows = (await session.execute(stmt)).all()
    return [
        LeaderboardEntry(
            rank=idx,
            user_id=user.id,
            handle=user.handle,
            dialect=user.dialect,
            points=user.points,
            submitted_clips=int(submitted_clips),
            validated_clips=int(validated_clips),
            votes_cast=int(votes_cast),
        )
        for idx, (user, submitted_clips, validated_clips, votes_cast) in enumerate(rows, start=1)
    ]

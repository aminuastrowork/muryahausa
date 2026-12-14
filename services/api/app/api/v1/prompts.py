from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.models import AudioClip, Dialect, Domain, Prompt
from app.schemas.v1 import PromptResponse

router = APIRouter(prefix="/prompts", tags=["prompts"])


@router.get("/next", response_model=PromptResponse)
async def get_next_prompt(
    dialect: Dialect | None = Query(default=None),
    domain: Domain | None = Query(default=None),
    user_id: UUID | None = Query(default=None),
    exclude_prompt_id: UUID | None = Query(default=None),
    session: AsyncSession = Depends(get_db),
) -> Prompt:
    """Return the next active prompt, prioritizing prompts with fewest recordings."""

    def _base_query(*, include_user_filter: bool, include_exclude_filter: bool):
        stmt = (
            select(Prompt)
            .outerjoin(AudioClip, AudioClip.prompt_id == Prompt.id)
            .where(Prompt.is_active.is_(True))
        )
        if dialect is not None:
            stmt = stmt.where(Prompt.dialect == dialect)
        if domain is not None:
            stmt = stmt.where(Prompt.domain == domain)
        if include_user_filter and user_id is not None:
            recorded_subq = select(AudioClip.prompt_id).where(AudioClip.user_id == user_id)
            stmt = stmt.where(Prompt.id.notin_(recorded_subq))
        if include_exclude_filter and exclude_prompt_id is not None:
            stmt = stmt.where(Prompt.id != exclude_prompt_id)
        return (
            stmt.group_by(Prompt.id)
            .order_by(func.count(AudioClip.id).asc(), Prompt.created_at.asc())
            .limit(1)
        )

    prompt = await session.scalar(
        _base_query(include_user_filter=True, include_exclude_filter=True)
    )
    if prompt is None and user_id is not None:
        prompt = await session.scalar(
            _base_query(include_user_filter=False, include_exclude_filter=True)
        )
    if prompt is None and exclude_prompt_id is not None:
        prompt = await session.scalar(
            _base_query(include_user_filter=False, include_exclude_filter=False)
        )

    if prompt is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No matching active prompts found",
        )
    return prompt

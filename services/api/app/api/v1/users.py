from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.security import get_current_user, hash_password
from app.models import User
from app.schemas.v1 import OnboardRequest, ProfileUpdateRequest, UserResponse

router = APIRouter(prefix="/users", tags=["users"])


@router.post("/onboard", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def onboard_user(
    payload: OnboardRequest,
    session: AsyncSession = Depends(get_db),
) -> User:
    existing = await session.scalar(select(User).where(User.handle == payload.handle))
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Handle already registered. Sign in via /v1/auth/login.",
        )

    user = User(
        handle=payload.handle,
        password_hash=hash_password(payload.password) if payload.password else None,
        dialect=payload.dialect,
        age_group=payload.age_group,
        consent_tier=payload.consent_tier,
    )
    session.add(user)
    await session.commit()
    await session.refresh(user)
    return user


@router.patch("/me", response_model=UserResponse)
async def update_my_profile(
    payload: ProfileUpdateRequest,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
) -> User:
    if payload.dialect is not None:
        current_user.dialect = payload.dialect
    if payload.age_group is not None:
        current_user.age_group = payload.age_group
    if payload.consent_tier is not None:
        current_user.consent_tier = payload.consent_tier
    await session.commit()
    await session.refresh(current_user)
    return current_user

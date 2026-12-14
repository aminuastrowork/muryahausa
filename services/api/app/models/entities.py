from datetime import UTC, datetime
from uuid import UUID, uuid4

from sqlalchemy import (
    Boolean,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base
from app.models.enums import (
    AgeGroup,
    ClipStatus,
    ConsentTier,
    Dialect,
    Domain,
    VoteDecision,
)


def utc_now() -> datetime:
    return datetime.now(UTC)


def _enum_col(enum_cls: type, length: int = 32) -> Enum:
    return Enum(
        enum_cls,
        values_callable=lambda obj: [item.value for item in obj],
        native_enum=False,
        length=length,
    )


class User(Base):
    __tablename__ = "users"

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    handle: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    password_hash: Mapped[str | None] = mapped_column(String(255), nullable=True)
    dialect: Mapped[Dialect] = mapped_column(_enum_col(Dialect), nullable=False)
    age_group: Mapped[AgeGroup] = mapped_column(_enum_col(AgeGroup), nullable=False)
    consent_tier: Mapped[ConsentTier] = mapped_column(
        _enum_col(ConsentTier), nullable=False, default=ConsentTier.OPEN_CC
    )
    points: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )

    clips: Mapped[list["AudioClip"]] = relationship(back_populates="user")
    votes: Mapped[list["ValidationVote"]] = relationship(back_populates="voter")


class Prompt(Base):
    __tablename__ = "prompts"

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    text: Mapped[str] = mapped_column(Text, unique=True, nullable=False)
    dialect: Mapped[Dialect] = mapped_column(_enum_col(Dialect), index=True, nullable=False)
    domain: Mapped[Domain] = mapped_column(_enum_col(Domain), index=True, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )

    clips: Mapped[list["AudioClip"]] = relationship(back_populates="prompt")


class AudioClip(Base):
    __tablename__ = "audio_clips"

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    prompt_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("prompts.id", ondelete="CASCADE"), index=True, nullable=False
    )
    user_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    object_key: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    content_type: Mapped[str] = mapped_column(String(64), nullable=False)
    dialect: Mapped[Dialect] = mapped_column(_enum_col(Dialect), index=True, nullable=False)
    domain: Mapped[Domain] = mapped_column(_enum_col(Domain), index=True, nullable=False)
    consent_tier: Mapped[ConsentTier] = mapped_column(_enum_col(ConsentTier), nullable=False)
    duration_sec: Mapped[float | None] = mapped_column(Float, nullable=True)
    status: Mapped[ClipStatus] = mapped_column(
        _enum_col(ClipStatus), index=True, nullable=False, default=ClipStatus.PENDING_UPLOAD
    )
    approve_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    reject_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )

    prompt: Mapped["Prompt"] = relationship(back_populates="clips")
    user: Mapped["User"] = relationship(back_populates="clips")
    votes: Mapped[list["ValidationVote"]] = relationship(back_populates="clip")


class ValidationVote(Base):
    __tablename__ = "validation_votes"
    __table_args__ = (
        UniqueConstraint("clip_id", "voter_id", name="uq_validation_votes_clip_voter"),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    clip_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("audio_clips.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    voter_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    decision: Mapped[VoteDecision] = mapped_column(_enum_col(VoteDecision, 16), nullable=False)
    reason: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )

    clip: Mapped["AudioClip"] = relationship(back_populates="votes")
    voter: Mapped["User"] = relationship(back_populates="votes")

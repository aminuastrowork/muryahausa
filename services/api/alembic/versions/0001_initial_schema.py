"""Initial MuryaHausa schema: users, prompts, audio_clips, validation_votes

Revision ID: 0001_initial
Revises:
Create Date: 2026-12-14
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0001_initial"
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("handle", sa.String(length=64), nullable=False),
        sa.Column("dialect", sa.String(length=32), nullable=False),
        sa.Column("age_group", sa.String(length=32), nullable=False),
        sa.Column("consent_tier", sa.String(length=32), nullable=False),
        sa.Column("points", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("handle"),
    )
    op.create_index("ix_users_handle", "users", ["handle"], unique=True)

    op.create_table(
        "prompts",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("text", sa.Text(), nullable=False),
        sa.Column("dialect", sa.String(length=32), nullable=False),
        sa.Column("domain", sa.String(length=32), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("text"),
    )
    op.create_index("ix_prompts_dialect", "prompts", ["dialect"], unique=False)
    op.create_index("ix_prompts_domain", "prompts", ["domain"], unique=False)

    op.create_table(
        "audio_clips",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("prompt_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("object_key", sa.String(length=255), nullable=False),
        sa.Column("content_type", sa.String(length=64), nullable=False),
        sa.Column("dialect", sa.String(length=32), nullable=False),
        sa.Column("domain", sa.String(length=32), nullable=False),
        sa.Column("consent_tier", sa.String(length=32), nullable=False),
        sa.Column("duration_sec", sa.Float(), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("approve_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("reject_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["prompt_id"], ["prompts.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("object_key"),
    )
    op.create_index("ix_audio_clips_dialect", "audio_clips", ["dialect"], unique=False)
    op.create_index("ix_audio_clips_domain", "audio_clips", ["domain"], unique=False)
    op.create_index("ix_audio_clips_prompt_id", "audio_clips", ["prompt_id"], unique=False)
    op.create_index("ix_audio_clips_status", "audio_clips", ["status"], unique=False)
    op.create_index("ix_audio_clips_user_id", "audio_clips", ["user_id"], unique=False)

    op.create_table(
        "validation_votes",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("clip_id", sa.Uuid(), nullable=False),
        sa.Column("voter_id", sa.Uuid(), nullable=False),
        sa.Column("decision", sa.String(length=16), nullable=False),
        sa.Column("reason", sa.String(length=255), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["clip_id"], ["audio_clips.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["voter_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("clip_id", "voter_id", name="uq_validation_votes_clip_voter"),
    )
    op.create_index("ix_validation_votes_clip_id", "validation_votes", ["clip_id"], unique=False)
    op.create_index("ix_validation_votes_voter_id", "validation_votes", ["voter_id"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_validation_votes_voter_id", table_name="validation_votes")
    op.drop_index("ix_validation_votes_clip_id", table_name="validation_votes")
    op.drop_table("validation_votes")

    op.drop_index("ix_audio_clips_user_id", table_name="audio_clips")
    op.drop_index("ix_audio_clips_status", table_name="audio_clips")
    op.drop_index("ix_audio_clips_prompt_id", table_name="audio_clips")
    op.drop_index("ix_audio_clips_domain", table_name="audio_clips")
    op.drop_index("ix_audio_clips_dialect", table_name="audio_clips")
    op.drop_table("audio_clips")

    op.drop_index("ix_prompts_domain", table_name="prompts")
    op.drop_index("ix_prompts_dialect", table_name="prompts")
    op.drop_table("prompts")

    op.drop_index("ix_users_handle", table_name="users")
    op.drop_table("users")

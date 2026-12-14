"""Add configurable daily goals and in-app reminders.

Revision ID: 0006_study_preferences
Revises: 0005_flashcard_review_time
"""
from alembic import op
import sqlalchemy as sa

revision = "0006_study_preferences"
down_revision = "0005_flashcard_review_time"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("student_profiles", sa.Column("daily_goal_actions", sa.Integer(), nullable=False, server_default="3"))
    op.add_column("student_profiles", sa.Column("reminder_enabled", sa.Boolean(), nullable=False, server_default=sa.false()))
    op.add_column("student_profiles", sa.Column("reminder_time", sa.String(length=5), nullable=False, server_default="18:00"))


def downgrade() -> None:
    op.drop_column("student_profiles", "reminder_time")
    op.drop_column("student_profiles", "reminder_enabled")
    op.drop_column("student_profiles", "daily_goal_actions")

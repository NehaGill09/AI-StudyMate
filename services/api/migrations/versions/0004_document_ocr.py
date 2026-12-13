"""Add async OCR state and retained source PDF bytes.

Revision ID: 0004_document_ocr
Revises: 0003_quizzes_analytics
"""
from alembic import op
import sqlalchemy as sa

revision = "0004_document_ocr"
down_revision = "0003_quizzes_analytics"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("study_documents", sa.Column("processing_status", sa.String(length=20), nullable=False, server_default="ready"))
    op.add_column("study_documents", sa.Column("processing_error", sa.String(length=500), nullable=False, server_default=""))
    op.add_column("study_documents", sa.Column("source_data", sa.LargeBinary(), nullable=True))
    op.add_column("study_documents", sa.Column("processed_at", sa.DateTime(timezone=True), nullable=True))
    op.execute("UPDATE study_documents SET processed_at = created_at WHERE processing_status = 'ready'")


def downgrade() -> None:
    op.drop_column("study_documents", "processed_at")
    op.drop_column("study_documents", "source_data")
    op.drop_column("study_documents", "processing_error")
    op.drop_column("study_documents", "processing_status")

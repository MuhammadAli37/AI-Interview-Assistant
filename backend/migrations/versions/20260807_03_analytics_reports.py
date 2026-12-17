"""Add analytics reports and learning data.

Revision ID: 20260807_03
Revises: 20260807_02
"""

from alembic import op
import sqlalchemy as sa


revision = "20260807_03"
down_revision = "20260807_02"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "performance_reports",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("interview_session_id", sa.Integer(), nullable=False),
        sa.Column("resume_id", sa.Integer(), nullable=False),
        sa.Column("overall_score", sa.Float(), nullable=False),
        sa.Column("technical_score", sa.Float(), nullable=False),
        sa.Column("communication_score", sa.Float(), nullable=False),
        sa.Column("body_language_score", sa.Float(), nullable=False),
        sa.Column("confidence_score", sa.Float(), nullable=False),
        sa.Column("resume_score", sa.Float(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["interview_session_id"], ["interview_sessions.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["resume_id"], ["resumes.id"]),
    )
    op.create_index("ix_performance_reports_user_id", "performance_reports", ["user_id"])
    op.create_index("ix_performance_reports_interview_session_id", "performance_reports", ["interview_session_id"])
    op.create_index("ix_performance_reports_created_at", "performance_reports", ["created_at"])

    op.create_table(
        "performance_metrics",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("report_id", sa.Integer(), nullable=False),
        sa.Column("metric_name", sa.String(100), nullable=False),
        sa.Column("metric_value", sa.Float(), nullable=False),
        sa.Column("metric_category", sa.String(100), nullable=False),
        sa.ForeignKeyConstraint(["report_id"], ["performance_reports.id"], ondelete="CASCADE"),
    )
    op.create_index("ix_performance_metrics_report_id", "performance_metrics", ["report_id"])

    op.create_table(
        "career_recommendations",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("report_id", sa.Integer(), nullable=False),
        sa.Column("recommendation", sa.Text(), nullable=False),
        sa.Column("priority", sa.String(30), nullable=False),
        sa.Column("category", sa.String(80), nullable=False),
        sa.ForeignKeyConstraint(["report_id"], ["performance_reports.id"], ondelete="CASCADE"),
    )
    op.create_index("ix_career_recommendations_report_id", "career_recommendations", ["report_id"])

    op.create_table(
        "learning_plans",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("report_id", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("estimated_hours", sa.Float(), nullable=False),
        sa.Column("status", sa.String(30), nullable=False),
        sa.Column("details", sa.JSON(), nullable=True),
        sa.ForeignKeyConstraint(["report_id"], ["performance_reports.id"], ondelete="CASCADE"),
    )
    op.create_index("ix_learning_plans_report_id", "learning_plans", ["report_id"])


def downgrade() -> None:
    op.drop_index("ix_learning_plans_report_id", table_name="learning_plans")
    op.drop_table("learning_plans")
    op.drop_index("ix_career_recommendations_report_id", table_name="career_recommendations")
    op.drop_table("career_recommendations")
    op.drop_index("ix_performance_metrics_report_id", table_name="performance_metrics")
    op.drop_table("performance_metrics")
    op.drop_index("ix_performance_reports_created_at", table_name="performance_reports")
    op.drop_index("ix_performance_reports_interview_session_id", table_name="performance_reports")
    op.drop_index("ix_performance_reports_user_id", table_name="performance_reports")
    op.drop_table("performance_reports")

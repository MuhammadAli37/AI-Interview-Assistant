from alembic import op
import sqlalchemy as sa

revision = "20260807_02"
down_revision = "20260807_01"
branch_labels = None
depends_on = None

def upgrade():
    op.create_table("body_language_sessions", sa.Column("id",sa.Integer(),primary_key=True), sa.Column("interview_session_id",sa.Integer(),sa.ForeignKey("interview_sessions.id",ondelete="CASCADE"),nullable=False), sa.Column("started_at",sa.DateTime(timezone=True),server_default=sa.func.now()), sa.Column("completed_at",sa.DateTime(timezone=True)), sa.Column("average_score",sa.Float()))
    op.create_index("ix_body_language_sessions_interview_session_id","body_language_sessions",["interview_session_id"])
    op.create_table("body_language_frames", sa.Column("id",sa.Integer(),primary_key=True), sa.Column("session_id",sa.Integer(),sa.ForeignKey("body_language_sessions.id",ondelete="CASCADE"),nullable=False), sa.Column("timestamp",sa.DateTime(timezone=True),server_default=sa.func.now()), sa.Column("eye_contact",sa.Float(),nullable=False,server_default="0"), sa.Column("posture",sa.Float(),nullable=False,server_default="0"), sa.Column("head_pose",sa.JSON()), sa.Column("smile",sa.Float(),nullable=False,server_default="0"), sa.Column("blink_rate",sa.Float(),nullable=False,server_default="0"), sa.Column("attention",sa.Float(),nullable=False,server_default="0"), sa.Column("confidence",sa.Float(),nullable=False,server_default="0"), sa.Column("face_visible",sa.Boolean(),nullable=False,server_default=sa.false()), sa.Column("hands_visible",sa.Boolean(),nullable=False,server_default=sa.false()))
    op.create_index("ix_body_language_frames_session_id","body_language_frames",["session_id"])
    op.create_table("body_language_summaries", sa.Column("id",sa.Integer(),primary_key=True), sa.Column("session_id",sa.Integer(),sa.ForeignKey("body_language_sessions.id",ondelete="CASCADE"),nullable=False), sa.Column("average_eye_contact",sa.Float(),nullable=False,server_default="0"), sa.Column("average_posture",sa.Float(),nullable=False,server_default="0"), sa.Column("average_attention",sa.Float(),nullable=False,server_default="0"), sa.Column("average_confidence",sa.Float(),nullable=False,server_default="0"), sa.Column("average_smile",sa.Float(),nullable=False,server_default="0"), sa.Column("average_blink_rate",sa.Float(),nullable=False,server_default="0"), sa.Column("overall_score",sa.Float(),nullable=False,server_default="0"), sa.UniqueConstraint("session_id"))
    op.create_index("ix_body_language_summaries_session_id","body_language_summaries",["session_id"])

def downgrade():
    op.drop_table("body_language_summaries"); op.drop_table("body_language_frames"); op.drop_index("ix_body_language_sessions_interview_session_id",table_name="body_language_sessions"); op.drop_table("body_language_sessions")

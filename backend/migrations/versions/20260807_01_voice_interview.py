from alembic import op
import sqlalchemy as sa

revision = "20260807_01"
down_revision = "20260806_02"
branch_labels = None
depends_on = None

def upgrade():
    op.create_table("voice_sessions", sa.Column("id",sa.Integer(),primary_key=True), sa.Column("interview_session_id",sa.Integer(),sa.ForeignKey("interview_sessions.id",ondelete="CASCADE"),nullable=False), sa.Column("voice_name",sa.String(40),nullable=False,server_default="alloy"), sa.Column("language",sa.String(12),nullable=False,server_default="en"), sa.Column("status",sa.String(30),nullable=False,server_default="active"), sa.Column("started_at",sa.DateTime(timezone=True),server_default=sa.func.now()), sa.Column("completed_at",sa.DateTime(timezone=True)))
    op.create_index("ix_voice_sessions_interview_session_id","voice_sessions",["interview_session_id"]); op.create_index("ix_voice_sessions_status","voice_sessions",["status"])
    op.create_table("voice_recordings", sa.Column("id",sa.Integer(),primary_key=True), sa.Column("voice_session_id",sa.Integer(),sa.ForeignKey("voice_sessions.id",ondelete="CASCADE"),nullable=False), sa.Column("audio_path",sa.String(500),nullable=False), sa.Column("duration_seconds",sa.Integer()), sa.Column("created_at",sa.DateTime(timezone=True),server_default=sa.func.now()))
    op.create_index("ix_voice_recordings_voice_session_id","voice_recordings",["voice_session_id"])
    op.create_table("voice_transcripts", sa.Column("id",sa.Integer(),primary_key=True), sa.Column("recording_id",sa.Integer(),sa.ForeignKey("voice_recordings.id",ondelete="CASCADE"),nullable=False), sa.Column("transcript",sa.Text(),nullable=False), sa.Column("confidence",sa.Float()), sa.Column("edited",sa.Boolean(),nullable=False,server_default=sa.false()), sa.Column("created_at",sa.DateTime(timezone=True),server_default=sa.func.now()), sa.UniqueConstraint("recording_id"))
    op.create_index("ix_voice_transcripts_recording_id","voice_transcripts",["recording_id"])

def downgrade():
    op.drop_table("voice_transcripts"); op.drop_table("voice_recordings"); op.drop_index("ix_voice_sessions_status",table_name="voice_sessions"); op.drop_index("ix_voice_sessions_interview_session_id",table_name="voice_sessions"); op.drop_table("voice_sessions")

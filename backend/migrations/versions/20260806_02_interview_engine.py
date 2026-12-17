from alembic import op
import sqlalchemy as sa

revision = "20260806_02"
down_revision = "20260806_01"
branch_labels = None
depends_on = None

def upgrade():
    op.create_table("interview_sessions", sa.Column("id",sa.Integer(),primary_key=True), sa.Column("user_id",sa.Integer(),sa.ForeignKey("users.id",ondelete="CASCADE"),nullable=False), sa.Column("resume_id",sa.Integer(),sa.ForeignKey("resumes.id",ondelete="RESTRICT"),nullable=False), sa.Column("role",sa.String(160),nullable=False), sa.Column("difficulty",sa.String(30),nullable=False), sa.Column("status",sa.String(30),nullable=False,server_default="created"), sa.Column("started_at",sa.DateTime(timezone=True)), sa.Column("completed_at",sa.DateTime(timezone=True)), sa.Column("overall_score",sa.Integer()))
    op.create_index("ix_interview_sessions_user_id","interview_sessions",["user_id"]); op.create_index("ix_interview_sessions_resume_id","interview_sessions",["resume_id"]); op.create_index("ix_interview_sessions_status","interview_sessions",["status"])
    op.create_table("interview_questions", sa.Column("id",sa.Integer(),primary_key=True), sa.Column("session_id",sa.Integer(),sa.ForeignKey("interview_sessions.id",ondelete="CASCADE"),nullable=False), sa.Column("question",sa.Text(),nullable=False), sa.Column("category",sa.String(50),nullable=False), sa.Column("difficulty",sa.String(30),nullable=False), sa.Column("order_number",sa.Integer(),nullable=False))
    op.create_index("ix_interview_questions_session_id","interview_questions",["session_id"])
    op.create_table("interview_answers", sa.Column("id",sa.Integer(),primary_key=True), sa.Column("question_id",sa.Integer(),sa.ForeignKey("interview_questions.id",ondelete="CASCADE"),nullable=False), sa.Column("answer",sa.Text(),nullable=False), sa.Column("duration_seconds",sa.Integer()), sa.Column("submitted_at",sa.DateTime(timezone=True),server_default=sa.func.now()), sa.UniqueConstraint("question_id"))
    op.create_index("ix_interview_answers_question_id","interview_answers",["question_id"])
    op.create_table("interview_feedback", sa.Column("id",sa.Integer(),primary_key=True), sa.Column("answer_id",sa.Integer(),sa.ForeignKey("interview_answers.id",ondelete="CASCADE"),nullable=False), sa.Column("score",sa.Integer(),nullable=False), sa.Column("strengths",sa.JSON()), sa.Column("weaknesses",sa.JSON()), sa.Column("improvements",sa.JSON()), sa.Column("ideal_answer",sa.Text()), sa.Column("technical_accuracy",sa.Integer()), sa.Column("communication_score",sa.Integer()), sa.Column("confidence_score",sa.Integer()), sa.Column("detailed_feedback",sa.Text()), sa.UniqueConstraint("answer_id"))
    op.create_index("ix_interview_feedback_answer_id","interview_feedback",["answer_id"])

def downgrade():
    op.drop_table("interview_feedback"); op.drop_table("interview_answers"); op.drop_table("interview_questions"); op.drop_index("ix_interview_sessions_status",table_name="interview_sessions"); op.drop_index("ix_interview_sessions_resume_id",table_name="interview_sessions"); op.drop_index("ix_interview_sessions_user_id",table_name="interview_sessions"); op.drop_table("interview_sessions")

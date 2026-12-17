from alembic import op
import sqlalchemy as sa
revision = "20260806_01"
down_revision = None
branch_labels = None
depends_on = None
def upgrade():
    op.create_table("resumes", sa.Column("id",sa.Integer(),primary_key=True), sa.Column("user_id",sa.Integer(),sa.ForeignKey("users.id",ondelete="CASCADE"),nullable=False), sa.Column("original_filename",sa.String(255),nullable=False), sa.Column("stored_filename",sa.String(255),nullable=False), sa.Column("file_size",sa.Integer(),nullable=False), sa.Column("file_type",sa.String(20),nullable=False), sa.Column("uploaded_at",sa.DateTime(timezone=True),server_default=sa.func.now()), sa.Column("analysis_status",sa.String(30),nullable=False,server_default="pending"), sa.UniqueConstraint("stored_filename"))
    op.create_index("ix_resumes_user_id","resumes",["user_id"]); op.create_index("ix_resumes_analysis_status","resumes",["analysis_status"])
    op.create_table("resume_analyses", sa.Column("id",sa.Integer(),primary_key=True), sa.Column("resume_id",sa.Integer(),sa.ForeignKey("resumes.id",ondelete="CASCADE"),nullable=False), sa.Column("summary",sa.Text()), sa.Column("education",sa.JSON()), sa.Column("experience",sa.JSON()), sa.Column("projects",sa.JSON()), sa.Column("skills",sa.JSON()), sa.Column("strengths",sa.JSON()), sa.Column("weaknesses",sa.JSON()), sa.Column("suggestions",sa.JSON()), sa.Column("resume_score",sa.Integer()), sa.Column("raw_ai_response",sa.JSON()), sa.Column("created_at",sa.DateTime(timezone=True),server_default=sa.func.now()), sa.UniqueConstraint("resume_id"))
    op.create_table("resume_skills", sa.Column("id",sa.Integer(),primary_key=True), sa.Column("resume_id",sa.Integer(),sa.ForeignKey("resumes.id",ondelete="CASCADE"),nullable=False), sa.Column("name",sa.String(120),nullable=False), sa.Column("category",sa.String(60),nullable=False,server_default="technical"))
    op.create_index("ix_resume_skills_resume_id","resume_skills",["resume_id"]); op.create_index("ix_resume_skills_name","resume_skills",["name"])
def downgrade():
    op.drop_table("resume_skills"); op.drop_table("resume_analyses"); op.drop_index("ix_resumes_analysis_status",table_name="resumes"); op.drop_index("ix_resumes_user_id",table_name="resumes"); op.drop_table("resumes")

"""add email notification fields

Revision ID: 2468a4c779fc
Revises: 891fe4baa17e
Create Date: 2026-12-24 12:10:24.113894

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '2468a4c779fc'
down_revision = '891fe4baa17e'
branch_labels = None
depends_on = None

def upgrade():
    with op.batch_alter_table('job_applications_details', schema=None) as batch_op:
        batch_op.add_column(sa.Column('updated_at', sa.DateTime(), server_default=sa.text('now()'), nullable=True))
        batch_op.add_column(sa.Column('interview_at', sa.DateTime(), nullable=True))
        batch_op.add_column(sa.Column('reminder_sent_at', sa.DateTime(), nullable=True))


def downgrade():
    with op.batch_alter_table('job_applications_details', schema=None) as batch_op:
        batch_op.drop_column('reminder_sent_at')
        batch_op.drop_column('interview_at')
        batch_op.drop_column('updated_at')
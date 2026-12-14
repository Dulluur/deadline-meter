"""Отдельная отметка о завершении практической части."""
from alembic import op
import sqlalchemy as sa

revision = "002"
down_revision = "001"


def upgrade():
    op.add_column("tasks", sa.Column("practical", sa.Boolean(), nullable=False, server_default="0"))
    op.execute("UPDATE tasks SET practical = 1 WHERE done = 1")


def downgrade():
    with op.batch_alter_table("tasks") as batch:
        batch.drop_column("practical")

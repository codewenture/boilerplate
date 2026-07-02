"""create accounts table

Revision ID: 0001
Revises:
Create Date: 2026-06-01
"""

from alembic import op
import sqlalchemy as sa
from db.helpers import timestamps_triggers, drop_timestamps_triggers

revision = '0001'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        'accounts',
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('uid', sa.String(length=36), nullable=False),
        sa.Column('status', sa.SmallInteger(), nullable=False, server_default='0'),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='0'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('username', sa.String(length=100), nullable=False),
        sa.Column('password', sa.Text(), nullable=False),
        sa.Column('name', sa.String(length=150), nullable=False),
        sa.Column('role', sa.Enum('super_admin', 'admin', 'user', name='account_role_enum'), nullable=False),
        sa.Column('active', sa.Boolean(), nullable=False, server_default='1'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('uid'),
        sa.UniqueConstraint('username'),
    )
    op.create_index('ix_accounts_uid', 'accounts', ['uid'], unique=True)
    op.create_index('ix_accounts_role', 'accounts', ['role'])
    op.create_index('ix_accounts_active', 'accounts', ['active'])
    op.create_index('ix_accounts_is_deleted', 'accounts', ['is_deleted'])

    for sql in timestamps_triggers('accounts'):
        op.execute(sql)


def downgrade() -> None:
    for sql in drop_timestamps_triggers('accounts'):
        op.execute(sql)

    op.drop_index('ix_accounts_is_deleted', table_name='accounts')
    op.drop_index('ix_accounts_active', table_name='accounts')
    op.drop_index('ix_accounts_role', table_name='accounts')
    op.drop_index('ix_accounts_uid', table_name='accounts')
    op.drop_table('accounts')
    sa.Enum(name='account_role_enum').drop(op.get_bind(), checkfirst=True)

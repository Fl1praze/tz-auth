"""change_user_role_to_single

Revision ID: 3a6a651e2dbd
Revises: 4a8f3ca53187
Create Date: 2025-12-30 17:58:32.840347

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '3a6a651e2dbd'
down_revision: Union[str, Sequence[str], None] = '4a8f3ca53187'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column('users', sa.Column('role_id', sa.Integer(), nullable=True))
    op.create_foreign_key('users_role_id_fkey', 'users', 'roles', ['role_id'], ['id'])
    
    op.execute("""
        UPDATE users 
        SET role_id = (
            SELECT role_id 
            FROM user_role 
            WHERE user_role.user_id = users.id 
            LIMIT 1
        )
    """)
    
    op.drop_table('user_role')


def downgrade() -> None:
    """Downgrade schema."""
    op.create_table('user_role',
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('role_id', sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(['role_id'], ['roles.id'], name='user_role_role_id_fkey'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], name='user_role_user_id_fkey'),
        sa.PrimaryKeyConstraint('user_id', 'role_id', name='user_role_pkey')
    )
    
    op.execute("""
        INSERT INTO user_role (user_id, role_id)
        SELECT id, role_id 
        FROM users 
        WHERE role_id IS NOT NULL
    """)
    
    op.drop_constraint('users_role_id_fkey', 'users', type_='foreignkey')
    op.drop_column('users', 'role_id')

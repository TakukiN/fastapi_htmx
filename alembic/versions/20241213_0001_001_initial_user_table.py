"""Initial user table

Revision ID: 001
Revises:
Create Date: 2024-12-13

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create users table."""
    op.create_table(
        "users",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False, comment="ユーザーID"),
        sa.Column("username", sa.String(50), nullable=False, comment="ユーザー名（ログインID）"),
        sa.Column("email", sa.String(255), nullable=False, comment="メールアドレス"),
        sa.Column("password_hash", sa.String(255), nullable=False, comment="パスワードハッシュ"),
        sa.Column("display_name", sa.String(100), nullable=True, comment="表示名"),
        sa.Column("role", sa.String(20), nullable=False, server_default="user", comment="ユーザー権限（admin/user）"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default="true", comment="アカウント有効フラグ"),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True, comment="論理削除日時"),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
            comment="作成日時",
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
            comment="更新日時",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    # Create indexes
    op.create_index("ix_users_username", "users", ["username"], unique=True)
    op.create_index("ix_users_email", "users", ["email"], unique=True)
    op.create_index("ix_users_role", "users", ["role"], unique=False)


def downgrade() -> None:
    """Drop users table."""
    op.drop_index("ix_users_role", table_name="users")
    op.drop_index("ix_users_email", table_name="users")
    op.drop_index("ix_users_username", table_name="users")
    op.drop_table("users")

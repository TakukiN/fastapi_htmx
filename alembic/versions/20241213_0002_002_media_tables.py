"""Media related tables

Revision ID: 002
Revises: 001
Create Date: 2024-12-13

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "002"
down_revision: Union[str, None] = "001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create media, tags, and related tables."""
    # Create medias table
    op.create_table(
        "medias",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False, comment="メディアID"),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False, comment="投稿者ユーザーID"),
        sa.Column("type", sa.String(20), nullable=False, comment="メディア種別（image/video/youtube）"),
        sa.Column("file_path", sa.String(500), nullable=True, comment="サーバ上のファイルパス"),
        sa.Column("youtube_url", sa.String(500), nullable=True, comment="YouTube動画URL"),
        sa.Column("youtube_video_id", sa.String(20), nullable=True, comment="YouTube動画ID"),
        sa.Column("title", sa.String(200), nullable=True, comment="タイトル"),
        sa.Column("description", sa.Text(), nullable=True, comment="説明文"),
        sa.Column("thumbnail_path", sa.String(500), nullable=True, comment="サムネイル画像パス"),
        sa.Column("shot_at", sa.DateTime(timezone=True), nullable=True, comment="撮影日時"),
        sa.Column("view_count", sa.Integer(), nullable=False, server_default="0", comment="閲覧数"),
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
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
    )
    op.create_index("ix_medias_user_id", "medias", ["user_id"])
    op.create_index("ix_medias_type", "medias", ["type"])
    op.create_index("ix_medias_youtube_video_id", "medias", ["youtube_video_id"])

    # Create tags table
    # Note: glossary_id FK will be added by 担当D when glossaries table is created
    op.create_table(
        "tags",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False, comment="タグID"),
        sa.Column("name", sa.String(50), nullable=False, comment="タグ名（上限50文字）"),
        sa.Column(
            "glossary_id",
            postgresql.UUID(as_uuid=True),
            nullable=True,
            comment="用語集ID（関連する用語がある場合）",
        ),
        sa.Column(
            "is_auto",
            sa.Boolean(),
            nullable=False,
            server_default="false",
            comment="自動生成フラグ（AIによる自動タグ付けの場合true）",
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
            comment="作成日時",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_tags_name", "tags", ["name"], unique=True)
    op.create_index("ix_tags_glossary_id", "tags", ["glossary_id"])

    # Create media_tags association table
    op.create_table(
        "media_tags",
        sa.Column("media_id", postgresql.UUID(as_uuid=True), nullable=False, comment="メディアID"),
        sa.Column("tag_id", postgresql.UUID(as_uuid=True), nullable=False, comment="タグID"),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
            comment="タグ付け日時",
        ),
        sa.PrimaryKeyConstraint("media_id", "tag_id"),
        sa.ForeignKeyConstraint(["media_id"], ["medias.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["tag_id"], ["tags.id"], ondelete="CASCADE"),
    )

    # Create likes table
    op.create_table(
        "likes",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False, comment="いいねID"),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False, comment="ユーザーID"),
        sa.Column("media_id", postgresql.UUID(as_uuid=True), nullable=False, comment="メディアID"),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
            comment="いいね日時",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["media_id"], ["medias.id"], ondelete="CASCADE"),
        sa.UniqueConstraint("user_id", "media_id", name="uq_likes_user_media"),
    )
    op.create_index("ix_likes_user_id", "likes", ["user_id"])
    op.create_index("ix_likes_media_id", "likes", ["media_id"])

    # Create favorites table
    op.create_table(
        "favorites",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False, comment="お気に入りID"),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False, comment="ユーザーID"),
        sa.Column("media_id", postgresql.UUID(as_uuid=True), nullable=False, comment="メディアID"),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
            comment="お気に入り登録日時",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["media_id"], ["medias.id"], ondelete="CASCADE"),
        sa.UniqueConstraint("user_id", "media_id", name="uq_favorites_user_media"),
    )
    op.create_index("ix_favorites_user_id", "favorites", ["user_id"])
    op.create_index("ix_favorites_media_id", "favorites", ["media_id"])

    # Create view_histories table
    op.create_table(
        "view_histories",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False, comment="閲覧履歴ID"),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False, comment="ユーザーID"),
        sa.Column("media_id", postgresql.UUID(as_uuid=True), nullable=False, comment="メディアID"),
        sa.Column(
            "viewed_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
            comment="閲覧日時",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["media_id"], ["medias.id"], ondelete="CASCADE"),
    )
    op.create_index("ix_view_histories_user_id", "view_histories", ["user_id"])
    op.create_index("ix_view_histories_media_id", "view_histories", ["media_id"])
    op.create_index("ix_view_histories_viewed_at", "view_histories", ["viewed_at"])


def downgrade() -> None:
    """Drop media, tags, and related tables."""
    # Drop view_histories table
    op.drop_index("ix_view_histories_viewed_at", table_name="view_histories")
    op.drop_index("ix_view_histories_media_id", table_name="view_histories")
    op.drop_index("ix_view_histories_user_id", table_name="view_histories")
    op.drop_table("view_histories")

    # Drop favorites table
    op.drop_index("ix_favorites_media_id", table_name="favorites")
    op.drop_index("ix_favorites_user_id", table_name="favorites")
    op.drop_table("favorites")

    # Drop likes table
    op.drop_index("ix_likes_media_id", table_name="likes")
    op.drop_index("ix_likes_user_id", table_name="likes")
    op.drop_table("likes")

    # Drop media_tags table
    op.drop_table("media_tags")

    # Drop tags table
    op.drop_index("ix_tags_glossary_id", table_name="tags")
    op.drop_index("ix_tags_name", table_name="tags")
    op.drop_table("tags")

    # Drop medias table
    op.drop_index("ix_medias_youtube_video_id", table_name="medias")
    op.drop_index("ix_medias_type", table_name="medias")
    op.drop_index("ix_medias_user_id", table_name="medias")
    op.drop_table("medias")

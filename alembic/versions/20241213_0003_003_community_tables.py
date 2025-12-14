"""Community related tables

Revision ID: 003
Revises: 002
Create Date: 2024-12-13

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "003"
down_revision: Union[str, None] = "002"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create community-related tables (comments, notifications, glossary, surveys, highlights)."""

    # Create glossaries table first (other tables may reference it)
    op.create_table(
        "glossaries",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False, comment="用語ID"),
        sa.Column("term", sa.String(100), nullable=False, comment="用語（上限100文字）"),
        sa.Column("definition", sa.String(500), nullable=False, comment="定義（上限500文字）"),
        sa.Column(
            "created_by",
            postgresql.UUID(as_uuid=True),
            nullable=True,
            comment="作成者ユーザーID",
        ),
        sa.Column(
            "updated_by",
            postgresql.UUID(as_uuid=True),
            nullable=True,
            comment="最終更新者ユーザーID",
        ),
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
        sa.ForeignKeyConstraint(["created_by"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["updated_by"], ["users.id"], ondelete="SET NULL"),
    )
    op.create_index("ix_glossaries_term", "glossaries", ["term"], unique=True)

    # Add FK to tags table for glossary_id (column already exists, just add FK constraint)
    op.create_foreign_key(
        "fk_tags_glossary_id",
        "tags",
        "glossaries",
        ["glossary_id"],
        ["id"],
        ondelete="SET NULL",
    )

    # Create comments table
    op.create_table(
        "comments",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False, comment="コメントID"),
        sa.Column(
            "media_id",
            postgresql.UUID(as_uuid=True),
            nullable=False,
            comment="メディアID",
        ),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            nullable=False,
            comment="投稿者ユーザーID",
        ),
        sa.Column("content", sa.String(1000), nullable=False, comment="コメント本文（上限1000文字）"),
        sa.Column("position_x", sa.Float(), nullable=True, comment="画像上のX座標（0-100%）"),
        sa.Column("position_y", sa.Float(), nullable=True, comment="画像上のY座標（0-100%）"),
        sa.Column("video_time", sa.Integer(), nullable=True, comment="動画の再生時間（秒）"),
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
        sa.ForeignKeyConstraint(["media_id"], ["medias.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
    )
    op.create_index("ix_comments_media_id", "comments", ["media_id"])
    op.create_index("ix_comments_user_id", "comments", ["user_id"])

    # Create comment_likes table
    op.create_table(
        "comment_likes",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False, comment="コメントいいねID"),
        sa.Column(
            "comment_id",
            postgresql.UUID(as_uuid=True),
            nullable=False,
            comment="コメントID",
        ),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            nullable=False,
            comment="いいねしたユーザーID",
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
            comment="作成日時",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["comment_id"], ["comments.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.UniqueConstraint("comment_id", "user_id", name="uq_comment_likes_comment_user"),
    )
    op.create_index("ix_comment_likes_comment_id", "comment_likes", ["comment_id"])
    op.create_index("ix_comment_likes_user_id", "comment_likes", ["user_id"])

    # Create notifications table
    op.create_table(
        "notifications",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False, comment="通知ID"),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            nullable=False,
            comment="通知先ユーザーID",
        ),
        sa.Column("type", sa.String(50), nullable=False, comment="通知種別（new_post/comment/like）"),
        sa.Column("title", sa.String(200), nullable=False, comment="通知タイトル"),
        sa.Column("message", sa.Text(), nullable=True, comment="通知メッセージ"),
        sa.Column(
            "is_read",
            sa.Boolean(),
            nullable=False,
            server_default="false",
            comment="既読フラグ",
        ),
        sa.Column(
            "related_media_id",
            postgresql.UUID(as_uuid=True),
            nullable=True,
            comment="関連メディアID",
        ),
        sa.Column(
            "related_comment_id",
            postgresql.UUID(as_uuid=True),
            nullable=True,
            comment="関連コメントID",
        ),
        sa.Column(
            "related_user_id",
            postgresql.UUID(as_uuid=True),
            nullable=True,
            comment="関連ユーザーID（通知を発生させたユーザー）",
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
            comment="作成日時",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["related_media_id"], ["medias.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["related_comment_id"], ["comments.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["related_user_id"], ["users.id"], ondelete="SET NULL"),
    )
    op.create_index("ix_notifications_user_id", "notifications", ["user_id"])
    op.create_index("ix_notifications_type", "notifications", ["type"])
    op.create_index("ix_notifications_is_read", "notifications", ["is_read"])
    op.create_index("ix_notifications_related_media_id", "notifications", ["related_media_id"])
    op.create_index("ix_notifications_related_comment_id", "notifications", ["related_comment_id"])
    op.create_index("ix_notifications_related_user_id", "notifications", ["related_user_id"])

    # Create highlights table
    op.create_table(
        "highlights",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False, comment="ハイライトID"),
        sa.Column("week_start", sa.Date(), nullable=False, comment="週開始日（月曜日）"),
        sa.Column(
            "media_id",
            postgresql.UUID(as_uuid=True),
            nullable=False,
            comment="メディアID",
        ),
        sa.Column("score", sa.Float(), nullable=False, server_default="0.0", comment="ハイライトスコア"),
        sa.Column("rank", sa.Integer(), nullable=False, comment="週内順位（1-10）"),
        sa.Column(
            "is_manual",
            sa.Boolean(),
            nullable=False,
            server_default="false",
            comment="手動選定フラグ",
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
            comment="作成日時",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["media_id"], ["medias.id"], ondelete="CASCADE"),
    )
    op.create_index("ix_highlights_week_start", "highlights", ["week_start"])
    op.create_index("ix_highlights_media_id", "highlights", ["media_id"])

    # Create recommended table
    op.create_table(
        "recommended",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False, comment="おすすめID"),
        sa.Column(
            "media_id",
            postgresql.UUID(as_uuid=True),
            nullable=False,
            comment="メディアID",
        ),
        sa.Column(
            "recommended_by",
            postgresql.UUID(as_uuid=True),
            nullable=True,
            comment="推薦した管理者ユーザーID",
        ),
        sa.Column(
            "display_order",
            sa.Integer(),
            nullable=False,
            server_default="0",
            comment="表示順（小さい方が優先）",
        ),
        sa.Column("start_date", sa.Date(), nullable=False, comment="表示開始日"),
        sa.Column("end_date", sa.Date(), nullable=True, comment="表示終了日"),
        sa.Column("reason", sa.String(500), nullable=True, comment="推薦理由"),
        sa.Column(
            "is_active",
            sa.Boolean(),
            nullable=False,
            server_default="true",
            comment="有効フラグ",
        ),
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
        sa.ForeignKeyConstraint(["media_id"], ["medias.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["recommended_by"], ["users.id"], ondelete="SET NULL"),
    )
    op.create_index("ix_recommended_media_id", "recommended", ["media_id"])
    op.create_index("ix_recommended_recommended_by", "recommended", ["recommended_by"])
    op.create_index("ix_recommended_display_order", "recommended", ["display_order"])
    op.create_index("ix_recommended_start_date", "recommended", ["start_date"])
    op.create_index("ix_recommended_end_date", "recommended", ["end_date"])
    op.create_index("ix_recommended_is_active", "recommended", ["is_active"])

    # Create surveys table
    op.create_table(
        "surveys",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False, comment="アンケートID"),
        sa.Column("title", sa.String(200), nullable=False, comment="アンケートタイトル"),
        sa.Column("description", sa.Text(), nullable=True, comment="アンケート説明"),
        sa.Column(
            "created_by",
            postgresql.UUID(as_uuid=True),
            nullable=True,
            comment="作成者ユーザーID",
        ),
        sa.Column(
            "is_active",
            sa.Boolean(),
            nullable=False,
            server_default="true",
            comment="有効フラグ",
        ),
        sa.Column("start_date", sa.DateTime(timezone=True), nullable=True, comment="開始日時"),
        sa.Column("end_date", sa.DateTime(timezone=True), nullable=True, comment="終了日時"),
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
        sa.ForeignKeyConstraint(["created_by"], ["users.id"], ondelete="SET NULL"),
    )
    op.create_index("ix_surveys_created_by", "surveys", ["created_by"])
    op.create_index("ix_surveys_is_active", "surveys", ["is_active"])
    op.create_index("ix_surveys_start_date", "surveys", ["start_date"])
    op.create_index("ix_surveys_end_date", "surveys", ["end_date"])

    # Create survey_questions table
    op.create_table(
        "survey_questions",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False, comment="質問ID"),
        sa.Column(
            "survey_id",
            postgresql.UUID(as_uuid=True),
            nullable=False,
            comment="アンケートID",
        ),
        sa.Column("question_text", sa.Text(), nullable=False, comment="質問文"),
        sa.Column(
            "question_type",
            sa.String(50),
            nullable=False,
            server_default="text",
            comment="質問種別（text/single_choice/multiple_choice/rating）",
        ),
        sa.Column(
            "options",
            postgresql.JSONB(),
            nullable=True,
            comment="選択肢（JSON配列）",
        ),
        sa.Column(
            "is_required",
            sa.Boolean(),
            nullable=False,
            server_default="true",
            comment="必須フラグ",
        ),
        sa.Column(
            "order",
            sa.Integer(),
            nullable=False,
            server_default="0",
            comment="表示順",
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
            comment="作成日時",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["survey_id"], ["surveys.id"], ondelete="CASCADE"),
    )
    op.create_index("ix_survey_questions_survey_id", "survey_questions", ["survey_id"])
    op.create_index("ix_survey_questions_order", "survey_questions", ["order"])

    # Create survey_responses table
    op.create_table(
        "survey_responses",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False, comment="回答ID"),
        sa.Column(
            "survey_id",
            postgresql.UUID(as_uuid=True),
            nullable=False,
            comment="アンケートID",
        ),
        sa.Column(
            "question_id",
            postgresql.UUID(as_uuid=True),
            nullable=False,
            comment="質問ID",
        ),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            nullable=False,
            comment="回答者ユーザーID",
        ),
        sa.Column("answer_text", sa.Text(), nullable=True, comment="テキスト回答"),
        sa.Column(
            "answer_choice",
            postgresql.JSONB(),
            nullable=True,
            comment="選択回答（単一または複数）",
        ),
        sa.Column("answer_rating", sa.Integer(), nullable=True, comment="評価回答（1-5など）"),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
            comment="作成日時",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["survey_id"], ["surveys.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["question_id"], ["survey_questions.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
    )
    op.create_index("ix_survey_responses_survey_id", "survey_responses", ["survey_id"])
    op.create_index("ix_survey_responses_question_id", "survey_responses", ["question_id"])
    op.create_index("ix_survey_responses_user_id", "survey_responses", ["user_id"])


def downgrade() -> None:
    """Drop community-related tables."""
    # Drop survey_responses table
    op.drop_index("ix_survey_responses_user_id", table_name="survey_responses")
    op.drop_index("ix_survey_responses_question_id", table_name="survey_responses")
    op.drop_index("ix_survey_responses_survey_id", table_name="survey_responses")
    op.drop_table("survey_responses")

    # Drop survey_questions table
    op.drop_index("ix_survey_questions_order", table_name="survey_questions")
    op.drop_index("ix_survey_questions_survey_id", table_name="survey_questions")
    op.drop_table("survey_questions")

    # Drop surveys table
    op.drop_index("ix_surveys_end_date", table_name="surveys")
    op.drop_index("ix_surveys_start_date", table_name="surveys")
    op.drop_index("ix_surveys_is_active", table_name="surveys")
    op.drop_index("ix_surveys_created_by", table_name="surveys")
    op.drop_table("surveys")

    # Drop recommended table
    op.drop_index("ix_recommended_is_active", table_name="recommended")
    op.drop_index("ix_recommended_end_date", table_name="recommended")
    op.drop_index("ix_recommended_start_date", table_name="recommended")
    op.drop_index("ix_recommended_display_order", table_name="recommended")
    op.drop_index("ix_recommended_recommended_by", table_name="recommended")
    op.drop_index("ix_recommended_media_id", table_name="recommended")
    op.drop_table("recommended")

    # Drop highlights table
    op.drop_index("ix_highlights_media_id", table_name="highlights")
    op.drop_index("ix_highlights_week_start", table_name="highlights")
    op.drop_table("highlights")

    # Drop notifications table
    op.drop_index("ix_notifications_related_user_id", table_name="notifications")
    op.drop_index("ix_notifications_related_comment_id", table_name="notifications")
    op.drop_index("ix_notifications_related_media_id", table_name="notifications")
    op.drop_index("ix_notifications_is_read", table_name="notifications")
    op.drop_index("ix_notifications_type", table_name="notifications")
    op.drop_index("ix_notifications_user_id", table_name="notifications")
    op.drop_table("notifications")

    # Drop comment_likes table
    op.drop_index("ix_comment_likes_user_id", table_name="comment_likes")
    op.drop_index("ix_comment_likes_comment_id", table_name="comment_likes")
    op.drop_table("comment_likes")

    # Drop comments table
    op.drop_index("ix_comments_user_id", table_name="comments")
    op.drop_index("ix_comments_media_id", table_name="comments")
    op.drop_table("comments")

    # Drop FK from tags table
    op.drop_constraint("fk_tags_glossary_id", "tags", type_="foreignkey")

    # Drop glossaries table
    op.drop_index("ix_glossaries_term", table_name="glossaries")
    op.drop_table("glossaries")

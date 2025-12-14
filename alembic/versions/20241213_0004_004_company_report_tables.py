"""Company, Report, Industry, and Usage tables

Revision ID: 004
Revises: 003
Create Date: 2024-12-13

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "004"
down_revision: Union[str, None] = "003"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create company, report, industry, usage, and related tables."""
    # Create companies table
    op.create_table(
        "companies",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False, comment="会社ID"),
        sa.Column("name", sa.String(200), nullable=False, comment="会社名"),
        sa.Column(
            "type",
            sa.String(20),
            nullable=False,
            comment="会社種別（competitor/customer/own）",
        ),
        sa.Column("url", sa.String(500), nullable=True, comment="会社URL"),
        sa.Column("description", sa.Text(), nullable=True, comment="説明"),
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
    op.create_index("ix_companies_name", "companies", ["name"])
    op.create_index("ix_companies_type", "companies", ["type"])

    # Create company_locations table
    op.create_table(
        "company_locations",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False, comment="所在地ID"),
        sa.Column(
            "company_id",
            postgresql.UUID(as_uuid=True),
            nullable=False,
            comment="会社ID",
        ),
        sa.Column("address", sa.String(500), nullable=True, comment="住所"),
        sa.Column("google_map_url", sa.String(1000), nullable=True, comment="GoogleMapURL"),
        sa.Column(
            "latitude",
            sa.Numeric(precision=10, scale=8),
            nullable=True,
            comment="緯度",
        ),
        sa.Column(
            "longitude",
            sa.Numeric(precision=11, scale=8),
            nullable=True,
            comment="経度",
        ),
        sa.Column(
            "is_primary",
            sa.Boolean(),
            nullable=False,
            server_default="false",
            comment="主要所在地フラグ",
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
        sa.ForeignKeyConstraint(["company_id"], ["companies.id"], ondelete="CASCADE"),
    )
    op.create_index("ix_company_locations_company_id", "company_locations", ["company_id"])

    # Create reports table
    op.create_table(
        "reports",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False, comment="レポートID"),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            nullable=False,
            comment="作成者ユーザーID",
        ),
        sa.Column("title", sa.String(200), nullable=False, comment="タイトル"),
        sa.Column("content", sa.Text(), nullable=True, comment="レポート内容"),
        sa.Column("visit_date", sa.Date(), nullable=False, comment="出張日"),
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
    op.create_index("ix_reports_user_id", "reports", ["user_id"])
    op.create_index("ix_reports_visit_date", "reports", ["visit_date"])

    # Create report_visitors table
    op.create_table(
        "report_visitors",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False, comment="同行者ID"),
        sa.Column(
            "report_id",
            postgresql.UUID(as_uuid=True),
            nullable=False,
            comment="レポートID",
        ),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            nullable=False,
            comment="同行者ユーザーID",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["report_id"], ["reports.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.UniqueConstraint("report_id", "user_id", name="uq_report_visitor"),
    )
    op.create_index("ix_report_visitors_report_id", "report_visitors", ["report_id"])
    op.create_index("ix_report_visitors_user_id", "report_visitors", ["user_id"])

    # Create media_companies association table
    op.create_table(
        "media_companies",
        sa.Column(
            "media_id",
            postgresql.UUID(as_uuid=True),
            nullable=False,
            comment="メディアID",
        ),
        sa.Column(
            "company_id",
            postgresql.UUID(as_uuid=True),
            nullable=False,
            comment="会社ID",
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
            comment="作成日時",
        ),
        sa.PrimaryKeyConstraint("media_id", "company_id"),
        sa.ForeignKeyConstraint(["media_id"], ["medias.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["company_id"], ["companies.id"], ondelete="CASCADE"),
    )

    # Create media_reports association table
    op.create_table(
        "media_reports",
        sa.Column(
            "media_id",
            postgresql.UUID(as_uuid=True),
            nullable=False,
            comment="メディアID",
        ),
        sa.Column(
            "report_id",
            postgresql.UUID(as_uuid=True),
            nullable=False,
            comment="レポートID",
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
            comment="作成日時",
        ),
        sa.PrimaryKeyConstraint("media_id", "report_id"),
        sa.ForeignKeyConstraint(["media_id"], ["medias.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["report_id"], ["reports.id"], ondelete="CASCADE"),
    )

    # Create report_companies association table
    op.create_table(
        "report_companies",
        sa.Column(
            "report_id",
            postgresql.UUID(as_uuid=True),
            nullable=False,
            comment="レポートID",
        ),
        sa.Column(
            "company_id",
            postgresql.UUID(as_uuid=True),
            nullable=False,
            comment="会社ID",
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
            comment="作成日時",
        ),
        sa.PrimaryKeyConstraint("report_id", "company_id"),
        sa.ForeignKeyConstraint(["report_id"], ["reports.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["company_id"], ["companies.id"], ondelete="CASCADE"),
    )

    # Create industries table
    op.create_table(
        "industries",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False, comment="業界ID"),
        sa.Column("name", sa.String(100), nullable=False, comment="業界名"),
        sa.Column("description", sa.Text(), nullable=True, comment="説明"),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
            comment="作成日時",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("name", name="uq_industries_name"),
    )

    # Create usages table
    op.create_table(
        "usages",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False, comment="用途ID"),
        sa.Column("name", sa.String(100), nullable=False, comment="用途名"),
        sa.Column(
            "industry_id",
            postgresql.UUID(as_uuid=True),
            nullable=False,
            comment="業界ID",
        ),
        sa.Column("description", sa.Text(), nullable=True, comment="説明"),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
            comment="作成日時",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["industry_id"], ["industries.id"], ondelete="CASCADE"),
    )
    op.create_index("ix_usages_industry_id", "usages", ["industry_id"])

    # Create media_usages association table
    op.create_table(
        "media_usages",
        sa.Column(
            "media_id",
            postgresql.UUID(as_uuid=True),
            nullable=False,
            comment="メディアID",
        ),
        sa.Column(
            "usage_id",
            postgresql.UUID(as_uuid=True),
            nullable=False,
            comment="用途ID",
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
            comment="作成日時",
        ),
        sa.PrimaryKeyConstraint("media_id", "usage_id"),
        sa.ForeignKeyConstraint(["media_id"], ["medias.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["usage_id"], ["usages.id"], ondelete="CASCADE"),
    )


def downgrade() -> None:
    """Drop company, report, industry, usage, and related tables."""
    # Drop media_usages table
    op.drop_table("media_usages")

    # Drop usages table
    op.drop_index("ix_usages_industry_id", table_name="usages")
    op.drop_table("usages")

    # Drop industries table
    op.drop_table("industries")

    # Drop report_companies table
    op.drop_table("report_companies")

    # Drop media_reports table
    op.drop_table("media_reports")

    # Drop media_companies table
    op.drop_table("media_companies")

    # Drop report_visitors table
    op.drop_index("ix_report_visitors_user_id", table_name="report_visitors")
    op.drop_index("ix_report_visitors_report_id", table_name="report_visitors")
    op.drop_table("report_visitors")

    # Drop reports table
    op.drop_index("ix_reports_visit_date", table_name="reports")
    op.drop_index("ix_reports_user_id", table_name="reports")
    op.drop_table("reports")

    # Drop company_locations table
    op.drop_index("ix_company_locations_company_id", table_name="company_locations")
    op.drop_table("company_locations")

    # Drop companies table
    op.drop_index("ix_companies_type", table_name="companies")
    op.drop_index("ix_companies_name", table_name="companies")
    op.drop_table("companies")

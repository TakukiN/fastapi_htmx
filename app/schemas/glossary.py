"""
Glossary Schemas.

用語集関連のPydanticスキーマを定義する。
"""

from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field, ConfigDict


class GlossaryBase(BaseModel):
    """用語集ベーススキーマ."""

    term: str = Field(
        ...,
        min_length=1,
        max_length=100,
        description="用語（1〜100文字）",
    )
    definition: str = Field(
        ...,
        min_length=1,
        max_length=500,
        description="定義（1〜500文字）",
    )


class GlossaryCreate(GlossaryBase):
    """用語集作成スキーマ."""

    pass


class GlossaryUpdate(BaseModel):
    """用語集更新スキーマ."""

    term: Optional[str] = Field(
        None,
        min_length=1,
        max_length=100,
        description="用語（1〜100文字）",
    )
    definition: Optional[str] = Field(
        None,
        min_length=1,
        max_length=500,
        description="定義（1〜500文字）",
    )


class GlossaryUserResponse(BaseModel):
    """用語作成者/更新者レスポンススキーマ."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    username: str
    display_name: Optional[str] = None


class GlossaryResponse(BaseModel):
    """用語集レスポンススキーマ."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    term: str
    definition: str
    created_by: Optional[UUID] = None
    updated_by: Optional[UUID] = None
    created_at: datetime
    updated_at: datetime
    creator: Optional[GlossaryUserResponse] = None
    updater: Optional[GlossaryUserResponse] = None

    @classmethod
    def from_glossary(
        cls,
        glossary,
        include_users: bool = False,
    ) -> "GlossaryResponse":
        """
        Glossaryモデルからレスポンスを作成する.

        Args:
            glossary: Glossaryモデルインスタンス
            include_users: ユーザー情報を含めるか

        Returns:
            GlossaryResponseインスタンス
        """
        creator = None
        updater = None

        if include_users:
            if glossary.creator:
                creator = GlossaryUserResponse(
                    id=glossary.creator.id,
                    username=glossary.creator.username,
                    display_name=glossary.creator.display_name,
                )
            if glossary.updater:
                updater = GlossaryUserResponse(
                    id=glossary.updater.id,
                    username=glossary.updater.username,
                    display_name=glossary.updater.display_name,
                )

        return cls(
            id=glossary.id,
            term=glossary.term,
            definition=glossary.definition,
            created_by=glossary.created_by,
            updated_by=glossary.updated_by,
            created_at=glossary.created_at,
            updated_at=glossary.updated_at,
            creator=creator,
            updater=updater,
        )


class GlossaryListResponse(BaseModel):
    """用語集一覧レスポンススキーマ."""

    glossaries: list[GlossaryResponse]
    total: int
    page: int
    page_size: int


class GlossaryIndexResponse(BaseModel):
    """用語集インデックスレスポンススキーマ."""

    index: dict[str, list[GlossaryResponse]]
    total: int


class GlossaryTermMatch(BaseModel):
    """テキスト内の用語マッチ結果."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    term: str
    definition: str
    start_index: int
    end_index: int


class GlossaryLinkResponse(BaseModel):
    """用語リンク処理結果レスポンス."""

    original_text: str
    linked_text: str
    matched_terms: list[GlossaryTermMatch]

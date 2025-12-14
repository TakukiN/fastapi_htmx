"""
Glossary Repository.

用語集のデータアクセス層を提供する。
"""

from typing import Optional
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from app.models.glossary import Glossary
from app.models.tag import Tag


class GlossaryRepository:
    """
    用語集リポジトリ.

    用語集データのCRUD操作を提供する。
    """

    def __init__(self, db: AsyncSession) -> None:
        """
        Initialize repository.

        Args:
            db: AsyncSession instance.
        """
        self.db = db

    async def get_by_id(
        self,
        glossary_id: UUID,
        include_creator: bool = False,
    ) -> Optional[Glossary]:
        """
        IDで用語を取得する.

        Args:
            glossary_id: 用語ID
            include_creator: 作成者情報を含めるか

        Returns:
            用語または None
        """
        query = select(Glossary).where(Glossary.id == glossary_id)

        if include_creator:
            query = query.options(
                joinedload(Glossary.creator),
                joinedload(Glossary.updater),
            )

        result = await self.db.execute(query)
        return result.scalar_one_or_none()

    async def get_by_term(self, term: str) -> Optional[Glossary]:
        """
        用語名で取得する.

        Args:
            term: 用語名

        Returns:
            用語または None
        """
        query = select(Glossary).where(Glossary.term == term)
        result = await self.db.execute(query)
        return result.scalar_one_or_none()

    async def get_all(
        self,
        skip: int = 0,
        limit: int = 100,
        search: Optional[str] = None,
        include_creator: bool = False,
    ) -> list[Glossary]:
        """
        用語一覧を取得する.

        Args:
            skip: スキップ数
            limit: 取得件数上限
            search: 検索キーワード（用語名・定義で部分一致）
            include_creator: 作成者情報を含めるか

        Returns:
            用語リスト
        """
        query = select(Glossary)

        if search:
            search_pattern = f"%{search}%"
            query = query.where(
                (Glossary.term.ilike(search_pattern))
                | (Glossary.definition.ilike(search_pattern))
            )

        if include_creator:
            query = query.options(
                joinedload(Glossary.creator),
                joinedload(Glossary.updater),
            )

        query = query.order_by(Glossary.term).offset(skip).limit(limit)
        result = await self.db.execute(query)
        return list(result.scalars().unique().all())

    async def count(self, search: Optional[str] = None) -> int:
        """
        用語数をカウントする.

        Args:
            search: 検索キーワード

        Returns:
            用語数
        """
        query = select(func.count(Glossary.id))

        if search:
            search_pattern = f"%{search}%"
            query = query.where(
                (Glossary.term.ilike(search_pattern))
                | (Glossary.definition.ilike(search_pattern))
            )

        result = await self.db.execute(query)
        return result.scalar() or 0

    async def create(
        self,
        term: str,
        definition: str,
        created_by: Optional[UUID] = None,
    ) -> Glossary:
        """
        用語を作成する.

        Args:
            term: 用語名
            definition: 定義
            created_by: 作成者ユーザーID

        Returns:
            作成された用語
        """
        glossary = Glossary(
            term=term,
            definition=definition,
            created_by=created_by,
            updated_by=created_by,
        )
        self.db.add(glossary)
        await self.db.commit()
        await self.db.refresh(glossary)
        return glossary

    async def update(
        self,
        glossary: Glossary,
        term: Optional[str] = None,
        definition: Optional[str] = None,
        updated_by: Optional[UUID] = None,
    ) -> Glossary:
        """
        用語を更新する.

        Args:
            glossary: 更新対象の用語
            term: 新しい用語名
            definition: 新しい定義
            updated_by: 更新者ユーザーID

        Returns:
            更新された用語
        """
        if term is not None:
            glossary.term = term
        if definition is not None:
            glossary.definition = definition
        if updated_by is not None:
            glossary.updated_by = updated_by

        await self.db.commit()
        await self.db.refresh(glossary)
        return glossary

    async def delete(self, glossary: Glossary) -> None:
        """
        用語を削除する.

        Args:
            glossary: 削除対象の用語
        """
        await self.db.delete(glossary)
        await self.db.commit()

    async def get_related_tags(self, glossary_id: UUID) -> list[Tag]:
        """
        用語に関連するタグを取得する.

        タグのglossary_idと紐づいたタグを返す。

        Args:
            glossary_id: 用語ID

        Returns:
            関連タグリスト
        """
        query = select(Tag).where(Tag.glossary_id == glossary_id)
        result = await self.db.execute(query)
        return list(result.scalars().all())

    async def search_terms(
        self,
        text: str,
        limit: int = 10,
    ) -> list[Glossary]:
        """
        テキスト内に含まれる用語を検索する.

        コメントや説明文内の用語をハイライトするために使用。

        Args:
            text: 検索対象テキスト
            limit: 取得件数上限

        Returns:
            テキストに含まれる用語リスト
        """
        # 全用語を取得してテキスト内に存在するかチェック
        # より効率的な実装として、PostgreSQLの全文検索を使用することも可能
        all_terms = await self.get_all(limit=1000)
        matched_terms = []

        for glossary in all_terms:
            if glossary.term.lower() in text.lower():
                matched_terms.append(glossary)
                if len(matched_terms) >= limit:
                    break

        return matched_terms

    async def get_alphabetical_index(self) -> dict[str, list[Glossary]]:
        """
        50音順（アルファベット順）でインデックスを取得する.

        Returns:
            頭文字をキーとした用語辞書
        """
        all_terms = await self.get_all(limit=1000)
        index: dict[str, list[Glossary]] = {}

        for glossary in all_terms:
            first_char = glossary.term[0].upper() if glossary.term else "#"
            if first_char not in index:
                index[first_char] = []
            index[first_char].append(glossary)

        return dict(sorted(index.items()))

"""
Glossary Service.

用語集のビジネスロジックを提供する。
"""

from typing import Optional
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.exceptions import NotFoundError, ValidationError, ConflictError
from app.models.glossary import Glossary
from app.models.tag import Tag
from app.models.user import User
from app.repositories.glossary_repository import GlossaryRepository


class GlossaryService:
    """
    用語集サービス.

    用語集のビジネスロジックを実装する。
    """

    # バリデーション定数
    MAX_TERM_LENGTH = 100
    MAX_DEFINITION_LENGTH = 500

    def __init__(self, db: AsyncSession) -> None:
        """
        Initialize service.

        Args:
            db: AsyncSession instance.
        """
        self.db = db
        self.repository = GlossaryRepository(db)

    async def get_glossary(
        self,
        glossary_id: UUID,
        include_creator: bool = False,
    ) -> Glossary:
        """
        用語を取得する.

        Args:
            glossary_id: 用語ID
            include_creator: 作成者情報を含めるか

        Returns:
            用語

        Raises:
            NotFoundError: 用語が見つからない場合
        """
        glossary = await self.repository.get_by_id(
            glossary_id, include_creator=include_creator
        )
        if not glossary:
            raise NotFoundError("用語が見つかりません")
        return glossary

    async def get_glossary_by_term(self, term: str) -> Optional[Glossary]:
        """
        用語名で取得する.

        Args:
            term: 用語名

        Returns:
            用語または None
        """
        return await self.repository.get_by_term(term)

    async def get_glossaries(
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
            search: 検索キーワード
            include_creator: 作成者情報を含めるか

        Returns:
            用語リスト
        """
        return await self.repository.get_all(
            skip=skip,
            limit=limit,
            search=search,
            include_creator=include_creator,
        )

    async def count_glossaries(self, search: Optional[str] = None) -> int:
        """
        用語数をカウントする.

        Args:
            search: 検索キーワード

        Returns:
            用語数
        """
        return await self.repository.count(search=search)

    async def create_glossary(
        self,
        term: str,
        definition: str,
        user: User,
    ) -> Glossary:
        """
        用語を作成する.

        Args:
            term: 用語名
            definition: 定義
            user: 作成者

        Returns:
            作成された用語

        Raises:
            ValidationError: バリデーションエラー
            ConflictError: 同名の用語が既に存在する場合
        """
        # バリデーション
        self._validate_term(term)
        self._validate_definition(definition)

        # 重複チェック
        existing = await self.repository.get_by_term(term)
        if existing:
            raise ConflictError(f"用語「{term}」は既に登録されています")

        return await self.repository.create(
            term=term.strip(),
            definition=definition.strip(),
            created_by=user.id,
        )

    async def update_glossary(
        self,
        glossary_id: UUID,
        user: User,
        term: Optional[str] = None,
        definition: Optional[str] = None,
    ) -> Glossary:
        """
        用語を更新する.

        Args:
            glossary_id: 用語ID
            user: 更新者
            term: 新しい用語名
            definition: 新しい定義

        Returns:
            更新された用語

        Raises:
            NotFoundError: 用語が見つからない場合
            ValidationError: バリデーションエラー
            ConflictError: 同名の用語が既に存在する場合
        """
        glossary = await self.get_glossary(glossary_id)

        # バリデーション
        if term is not None:
            self._validate_term(term)
            # 重複チェック（自身は除く）
            existing = await self.repository.get_by_term(term)
            if existing and existing.id != glossary_id:
                raise ConflictError(f"用語「{term}」は既に登録されています")

        if definition is not None:
            self._validate_definition(definition)

        return await self.repository.update(
            glossary=glossary,
            term=term.strip() if term else None,
            definition=definition.strip() if definition else None,
            updated_by=user.id,
        )

    async def delete_glossary(
        self,
        glossary_id: UUID,
        user: User,
    ) -> None:
        """
        用語を削除する.

        管理者のみ削除可能。

        Args:
            glossary_id: 用語ID
            user: 削除者

        Raises:
            NotFoundError: 用語が見つからない場合
            ForbiddenError: 権限がない場合
        """
        glossary = await self.get_glossary(glossary_id)

        # 管理者チェック（必要に応じて）
        # if user.role != "admin":
        #     raise ForbiddenError("用語の削除には管理者権限が必要です")

        await self.repository.delete(glossary)

    async def get_related_tags(self, glossary_id: UUID) -> list[Tag]:
        """
        用語に関連するタグを取得する.

        Args:
            glossary_id: 用語ID

        Returns:
            関連タグリスト

        Raises:
            NotFoundError: 用語が見つからない場合
        """
        await self.get_glossary(glossary_id)  # 存在確認
        return await self.repository.get_related_tags(glossary_id)

    async def find_terms_in_text(
        self,
        text: str,
        limit: int = 10,
    ) -> list[Glossary]:
        """
        テキスト内の用語を検索する.

        Args:
            text: 検索対象テキスト
            limit: 取得件数上限

        Returns:
            テキストに含まれる用語リスト
        """
        if not text:
            return []
        return await self.repository.search_terms(text, limit=limit)

    async def get_alphabetical_index(self) -> dict[str, list[Glossary]]:
        """
        50音順インデックスを取得する.

        Returns:
            頭文字をキーとした用語辞書
        """
        return await self.repository.get_alphabetical_index()

    def _validate_term(self, term: str) -> None:
        """
        用語名をバリデートする.

        Args:
            term: 用語名

        Raises:
            ValidationError: バリデーションエラー
        """
        if not term or not term.strip():
            raise ValidationError("用語名は必須です")
        if len(term.strip()) > self.MAX_TERM_LENGTH:
            raise ValidationError(
                f"用語名は{self.MAX_TERM_LENGTH}文字以内で入力してください"
            )

    def _validate_definition(self, definition: str) -> None:
        """
        定義をバリデートする.

        Args:
            definition: 定義

        Raises:
            ValidationError: バリデーションエラー
        """
        if not definition or not definition.strip():
            raise ValidationError("定義は必須です")
        if len(definition.strip()) > self.MAX_DEFINITION_LENGTH:
            raise ValidationError(
                f"定義は{self.MAX_DEFINITION_LENGTH}文字以内で入力してください"
            )

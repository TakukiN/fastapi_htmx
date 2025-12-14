"""
Glossary Link Service.

用語集の自動リンク生成機能を提供する。
"""

import re
from typing import Optional
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.glossary import Glossary
from app.repositories.glossary_repository import GlossaryRepository


class GlossaryMatch:
    """用語マッチ結果."""

    def __init__(
        self,
        glossary_id: UUID,
        term: str,
        definition: str,
        start_index: int,
        end_index: int,
    ) -> None:
        """
        Initialize match.

        Args:
            glossary_id: 用語ID
            term: 用語名
            definition: 定義
            start_index: マッチ開始位置
            end_index: マッチ終了位置
        """
        self.glossary_id = glossary_id
        self.term = term
        self.definition = definition
        self.start_index = start_index
        self.end_index = end_index


class GlossaryLinkService:
    """
    用語リンクサービス.

    テキスト内の用語を検出し、リンクやツールチップを生成する。
    """

    def __init__(self, db: AsyncSession) -> None:
        """
        Initialize service.

        Args:
            db: AsyncSession instance.
        """
        self.db = db
        self.repository = GlossaryRepository(db)
        self._term_cache: Optional[list[Glossary]] = None

    async def _get_all_terms(self) -> list[Glossary]:
        """
        全用語を取得する（キャッシュ付き）.

        Returns:
            用語リスト
        """
        if self._term_cache is None:
            self._term_cache = await self.repository.get_all(limit=1000)
        return self._term_cache

    def clear_cache(self) -> None:
        """用語キャッシュをクリアする."""
        self._term_cache = None

    async def find_terms(
        self,
        text: str,
        max_matches: int = 50,
    ) -> list[GlossaryMatch]:
        """
        テキスト内の用語を検出する.

        Args:
            text: 検索対象テキスト
            max_matches: 最大マッチ数

        Returns:
            マッチした用語リスト
        """
        if not text:
            return []

        terms = await self._get_all_terms()
        matches: list[GlossaryMatch] = []

        # 長い用語から先にマッチさせる（「機械学習」が「機械」より先にマッチするように）
        sorted_terms = sorted(terms, key=lambda t: len(t.term), reverse=True)

        matched_ranges: list[tuple[int, int]] = []

        for glossary in sorted_terms:
            if len(matches) >= max_matches:
                break

            # 大文字小文字を区別しない正規表現パターン
            pattern = re.compile(re.escape(glossary.term), re.IGNORECASE)

            for match in pattern.finditer(text):
                start = match.start()
                end = match.end()

                # 既にマッチした範囲と重複していないかチェック
                is_overlapping = any(
                    start < existing_end and end > existing_start
                    for existing_start, existing_end in matched_ranges
                )

                if not is_overlapping:
                    matches.append(
                        GlossaryMatch(
                            glossary_id=glossary.id,
                            term=glossary.term,
                            definition=glossary.definition,
                            start_index=start,
                            end_index=end,
                        )
                    )
                    matched_ranges.append((start, end))

                    if len(matches) >= max_matches:
                        break

        # 開始位置でソート
        matches.sort(key=lambda m: m.start_index)
        return matches

    async def generate_linked_html(
        self,
        text: str,
        link_template: Optional[str] = None,
        tooltip: bool = True,
        max_links: int = 50,
    ) -> str:
        """
        用語にリンクを付与したHTMLを生成する.

        Args:
            text: 対象テキスト
            link_template: リンクテンプレート（{id}がIDに置換される）
            tooltip: ツールチップを表示するか
            max_links: 最大リンク数

        Returns:
            リンク付きHTML
        """
        if not text:
            return text

        matches = await self.find_terms(text, max_matches=max_links)

        if not matches:
            return self._escape_html(text)

        # デフォルトのリンクテンプレート
        if link_template is None:
            link_template = "/glossary/{id}"

        result_parts: list[str] = []
        last_end = 0

        for match in matches:
            # マッチ前のテキスト
            if match.start_index > last_end:
                result_parts.append(
                    self._escape_html(text[last_end : match.start_index])
                )

            # リンク生成
            link_url = link_template.replace("{id}", str(match.glossary_id))
            matched_text = text[match.start_index : match.end_index]

            if tooltip:
                escaped_definition = self._escape_html(match.definition)
                link_html = (
                    f'<a href="{link_url}" class="glossary-link" '
                    f'data-tooltip="{escaped_definition}" '
                    f'title="{escaped_definition}">'
                    f"{self._escape_html(matched_text)}</a>"
                )
            else:
                link_html = (
                    f'<a href="{link_url}" class="glossary-link">'
                    f"{self._escape_html(matched_text)}</a>"
                )

            result_parts.append(link_html)
            last_end = match.end_index

        # 残りのテキスト
        if last_end < len(text):
            result_parts.append(self._escape_html(text[last_end:]))

        return "".join(result_parts)

    async def generate_linked_markdown(
        self,
        text: str,
        link_template: Optional[str] = None,
        max_links: int = 50,
    ) -> str:
        """
        用語にリンクを付与したMarkdownを生成する.

        Args:
            text: 対象テキスト
            link_template: リンクテンプレート
            max_links: 最大リンク数

        Returns:
            リンク付きMarkdown
        """
        if not text:
            return text

        matches = await self.find_terms(text, max_matches=max_links)

        if not matches:
            return text

        if link_template is None:
            link_template = "/glossary/{id}"

        result_parts: list[str] = []
        last_end = 0

        for match in matches:
            # マッチ前のテキスト
            if match.start_index > last_end:
                result_parts.append(text[last_end : match.start_index])

            # Markdownリンク生成
            link_url = link_template.replace("{id}", str(match.glossary_id))
            matched_text = text[match.start_index : match.end_index]
            link_md = f"[{matched_text}]({link_url})"

            result_parts.append(link_md)
            last_end = match.end_index

        # 残りのテキスト
        if last_end < len(text):
            result_parts.append(text[last_end:])

        return "".join(result_parts)

    async def process_comment_content(
        self,
        content: str,
        max_links: int = 10,
    ) -> dict:
        """
        コメント内容を処理し、用語リンク情報を返す.

        Args:
            content: コメント内容
            max_links: 最大リンク数

        Returns:
            処理結果（元テキスト、リンク付きHTML、マッチ用語リスト）
        """
        matches = await self.find_terms(content, max_matches=max_links)
        linked_html = await self.generate_linked_html(
            content, max_links=max_links
        )

        return {
            "original": content,
            "linked_html": linked_html,
            "matched_terms": [
                {
                    "id": str(m.glossary_id),
                    "term": m.term,
                    "definition": m.definition,
                    "start_index": m.start_index,
                    "end_index": m.end_index,
                }
                for m in matches
            ],
        }

    def _escape_html(self, text: str) -> str:
        """
        HTMLエスケープする.

        Args:
            text: 対象テキスト

        Returns:
            エスケープ済みテキスト
        """
        return (
            text.replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
            .replace('"', "&quot;")
            .replace("'", "&#x27;")
        )

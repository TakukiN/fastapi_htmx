"""
Glossary API Tests.

用語集関連APIのテストケースを定義する。
"""

import uuid

import pytest
import pytest_asyncio
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.glossary import Glossary
from app.models.user import User


@pytest_asyncio.fixture
async def test_glossary(db_session: AsyncSession, test_user: User) -> Glossary:
    """Create a test glossary term."""
    glossary = Glossary(
        term="テスト用語",
        definition="これはテスト用語の定義です。",
        created_by=test_user.id,
        updated_by=test_user.id,
    )
    db_session.add(glossary)
    await db_session.commit()
    await db_session.refresh(glossary)
    return glossary


@pytest_asyncio.fixture
async def multiple_glossaries(
    db_session: AsyncSession, test_user: User
) -> list[Glossary]:
    """Create multiple test glossary terms."""
    terms = [
        ("API", "Application Programming Interface"),
        ("CRUD", "Create, Read, Update, Delete"),
        ("REST", "Representational State Transfer"),
        ("JSON", "JavaScript Object Notation"),
        ("HTTP", "HyperText Transfer Protocol"),
    ]
    glossaries = []
    for term, definition in terms:
        glossary = Glossary(
            term=term,
            definition=definition,
            created_by=test_user.id,
            updated_by=test_user.id,
        )
        db_session.add(glossary)
        glossaries.append(glossary)

    await db_session.commit()
    for g in glossaries:
        await db_session.refresh(g)

    return glossaries


class TestGlossaryList:
    """Tests for glossary list endpoint."""

    @pytest.mark.asyncio
    async def test_get_glossaries_empty(
        self, client: AsyncClient
    ) -> None:
        """用語一覧取得 - 空の場合."""
        response = await client.get("/api/glossaries")
        assert response.status_code == 200

        data = response.json()
        assert data["glossaries"] == []
        assert data["total"] == 0

    @pytest.mark.asyncio
    async def test_get_glossaries_with_data(
        self,
        client: AsyncClient,
        multiple_glossaries: list[Glossary],
    ) -> None:
        """用語一覧取得 - データあり."""
        response = await client.get("/api/glossaries")
        assert response.status_code == 200

        data = response.json()
        assert len(data["glossaries"]) == 5
        assert data["total"] == 5

    @pytest.mark.asyncio
    async def test_get_glossaries_pagination(
        self,
        client: AsyncClient,
        multiple_glossaries: list[Glossary],
    ) -> None:
        """用語一覧取得 - ページネーション."""
        response = await client.get("/api/glossaries?page=1&page_size=2")
        assert response.status_code == 200

        data = response.json()
        assert len(data["glossaries"]) == 2
        assert data["total"] == 5
        assert data["page"] == 1
        assert data["page_size"] == 2

    @pytest.mark.asyncio
    async def test_get_glossaries_search(
        self,
        client: AsyncClient,
        multiple_glossaries: list[Glossary],
    ) -> None:
        """用語一覧取得 - 検索."""
        response = await client.get("/api/glossaries?search=API")
        assert response.status_code == 200

        data = response.json()
        # "API" matches both "API" term and "Application Programming Interface"
        assert data["total"] >= 1


class TestGlossaryIndex:
    """Tests for glossary index endpoint."""

    @pytest.mark.asyncio
    async def test_get_glossary_index(
        self,
        client: AsyncClient,
        multiple_glossaries: list[Glossary],
    ) -> None:
        """用語インデックス取得."""
        response = await client.get("/api/glossaries/index")
        assert response.status_code == 200

        data = response.json()
        assert "index" in data
        assert data["total"] == 5
        # Should have entries for A, C, H, J, R
        assert "A" in data["index"]  # API
        assert "C" in data["index"]  # CRUD


class TestGlossaryDetail:
    """Tests for glossary detail endpoint."""

    @pytest.mark.asyncio
    async def test_get_glossary(
        self,
        client: AsyncClient,
        test_glossary: Glossary,
    ) -> None:
        """用語詳細取得 - 正常系."""
        response = await client.get(f"/api/glossaries/{test_glossary.id}")
        assert response.status_code == 200

        data = response.json()
        assert data["term"] == "テスト用語"
        assert data["definition"] == "これはテスト用語の定義です。"

    @pytest.mark.asyncio
    async def test_get_glossary_not_found(
        self,
        client: AsyncClient,
    ) -> None:
        """用語詳細取得 - 存在しない."""
        fake_id = uuid.uuid4()
        response = await client.get(f"/api/glossaries/{fake_id}")
        assert response.status_code == 404


class TestGlossaryCreate:
    """Tests for glossary creation endpoint."""

    @pytest.mark.asyncio
    async def test_create_glossary_success(
        self,
        client: AsyncClient,
        auth_headers: dict,
    ) -> None:
        """用語登録 - 正常系."""
        response = await client.post(
            "/api/glossaries",
            json={
                "term": "新規用語",
                "definition": "新規用語の定義です。",
            },
            headers=auth_headers,
        )
        assert response.status_code == 201

        data = response.json()
        assert data["term"] == "新規用語"
        assert data["definition"] == "新規用語の定義です。"

    @pytest.mark.asyncio
    async def test_create_glossary_unauthorized(
        self,
        client: AsyncClient,
    ) -> None:
        """用語登録 - 未認証."""
        response = await client.post(
            "/api/glossaries",
            json={
                "term": "新規用語",
                "definition": "定義",
            },
        )
        assert response.status_code == 401

    @pytest.mark.asyncio
    async def test_create_glossary_duplicate(
        self,
        client: AsyncClient,
        test_glossary: Glossary,
        auth_headers: dict,
    ) -> None:
        """用語登録 - 重複."""
        response = await client.post(
            "/api/glossaries",
            json={
                "term": "テスト用語",  # Same as test_glossary
                "definition": "別の定義",
            },
            headers=auth_headers,
        )
        assert response.status_code == 409

    @pytest.mark.asyncio
    async def test_create_glossary_empty_term(
        self,
        client: AsyncClient,
        auth_headers: dict,
    ) -> None:
        """用語登録 - 空の用語名."""
        response = await client.post(
            "/api/glossaries",
            json={
                "term": "",
                "definition": "定義",
            },
            headers=auth_headers,
        )
        assert response.status_code == 422

    @pytest.mark.asyncio
    async def test_create_glossary_term_too_long(
        self,
        client: AsyncClient,
        auth_headers: dict,
    ) -> None:
        """用語登録 - 用語名が長すぎる."""
        response = await client.post(
            "/api/glossaries",
            json={
                "term": "a" * 101,
                "definition": "定義",
            },
            headers=auth_headers,
        )
        assert response.status_code == 422

    @pytest.mark.asyncio
    async def test_create_glossary_definition_too_long(
        self,
        client: AsyncClient,
        auth_headers: dict,
    ) -> None:
        """用語登録 - 定義が長すぎる."""
        response = await client.post(
            "/api/glossaries",
            json={
                "term": "用語",
                "definition": "a" * 501,
            },
            headers=auth_headers,
        )
        assert response.status_code == 422


class TestGlossaryUpdate:
    """Tests for glossary update endpoint."""

    @pytest.mark.asyncio
    async def test_update_glossary_success(
        self,
        client: AsyncClient,
        test_glossary: Glossary,
        auth_headers: dict,
    ) -> None:
        """用語更新 - 正常系."""
        response = await client.put(
            f"/api/glossaries/{test_glossary.id}",
            json={
                "term": "更新された用語",
                "definition": "更新された定義",
            },
            headers=auth_headers,
        )
        assert response.status_code == 200

        data = response.json()
        assert data["term"] == "更新された用語"
        assert data["definition"] == "更新された定義"

    @pytest.mark.asyncio
    async def test_update_glossary_partial(
        self,
        client: AsyncClient,
        test_glossary: Glossary,
        auth_headers: dict,
    ) -> None:
        """用語更新 - 部分更新."""
        response = await client.put(
            f"/api/glossaries/{test_glossary.id}",
            json={
                "definition": "定義だけ更新",
            },
            headers=auth_headers,
        )
        assert response.status_code == 200

        data = response.json()
        assert data["term"] == "テスト用語"  # Unchanged
        assert data["definition"] == "定義だけ更新"

    @pytest.mark.asyncio
    async def test_update_glossary_not_found(
        self,
        client: AsyncClient,
        auth_headers: dict,
    ) -> None:
        """用語更新 - 存在しない."""
        fake_id = uuid.uuid4()
        response = await client.put(
            f"/api/glossaries/{fake_id}",
            json={
                "term": "更新",
            },
            headers=auth_headers,
        )
        assert response.status_code == 404


class TestGlossaryDelete:
    """Tests for glossary deletion endpoint."""

    @pytest.mark.asyncio
    async def test_delete_glossary_success(
        self,
        client: AsyncClient,
        test_glossary: Glossary,
        auth_headers: dict,
    ) -> None:
        """用語削除 - 正常系."""
        response = await client.delete(
            f"/api/glossaries/{test_glossary.id}",
            headers=auth_headers,
        )
        assert response.status_code == 200

        data = response.json()
        assert data["message"] == "用語を削除しました"

    @pytest.mark.asyncio
    async def test_delete_glossary_not_found(
        self,
        client: AsyncClient,
        auth_headers: dict,
    ) -> None:
        """用語削除 - 存在しない."""
        fake_id = uuid.uuid4()
        response = await client.delete(
            f"/api/glossaries/{fake_id}",
            headers=auth_headers,
        )
        assert response.status_code == 404


class TestGlossaryRelatedMedias:
    """Tests for glossary related medias endpoint."""

    @pytest.mark.asyncio
    async def test_get_glossary_medias(
        self,
        client: AsyncClient,
        test_glossary: Glossary,
    ) -> None:
        """用語関連メディア取得."""
        response = await client.get(
            f"/api/glossaries/{test_glossary.id}/medias"
        )
        assert response.status_code == 200

        data = response.json()
        assert data["glossary_id"] == str(test_glossary.id)
        assert "related_tags" in data

"""
Glossary Router.

用語集関連のAPIエンドポイントを定義する。
"""

from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.middleware.auth import get_current_user
from app.middleware.csrf import validate_csrf_token
from app.models.user import User
from app.schemas.glossary import (
    GlossaryCreate,
    GlossaryIndexResponse,
    GlossaryListResponse,
    GlossaryResponse,
    GlossaryUpdate,
)
from app.schemas.user import MessageResponse
from app.services.glossary_service import GlossaryService

router = APIRouter()


@router.get("/glossaries", response_model=GlossaryListResponse)
async def get_glossaries(
    page: int = Query(1, ge=1, description="ページ番号"),
    page_size: int = Query(50, ge=1, le=100, description="ページサイズ"),
    search: Optional[str] = Query(None, description="検索キーワード"),
    db: AsyncSession = Depends(get_db),
) -> GlossaryListResponse:
    """
    用語一覧取得API.

    用語集の一覧を取得する。検索キーワードで絞り込み可能。

    Args:
        page: ページ番号
        page_size: ページサイズ
        search: 検索キーワード
        db: データベースセッション

    Returns:
        用語一覧
    """
    glossary_service = GlossaryService(db)
    skip = (page - 1) * page_size

    glossaries = await glossary_service.get_glossaries(
        skip=skip,
        limit=page_size,
        search=search,
        include_creator=True,
    )
    total = await glossary_service.count_glossaries(search=search)

    return GlossaryListResponse(
        glossaries=[
            GlossaryResponse.from_glossary(g, include_users=True)
            for g in glossaries
        ],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/glossaries/index", response_model=GlossaryIndexResponse)
async def get_glossary_index(
    db: AsyncSession = Depends(get_db),
) -> GlossaryIndexResponse:
    """
    用語インデックス取得API.

    50音順（アルファベット順）でグループ化された用語一覧を取得する。

    Args:
        db: データベースセッション

    Returns:
        用語インデックス
    """
    glossary_service = GlossaryService(db)
    index = await glossary_service.get_alphabetical_index()

    # 変換
    response_index: dict[str, list[GlossaryResponse]] = {}
    total = 0
    for key, glossaries in index.items():
        response_index[key] = [
            GlossaryResponse.from_glossary(g, include_users=False)
            for g in glossaries
        ]
        total += len(glossaries)

    return GlossaryIndexResponse(index=response_index, total=total)


@router.get("/glossaries/{glossary_id}", response_model=GlossaryResponse)
async def get_glossary(
    glossary_id: UUID,
    db: AsyncSession = Depends(get_db),
) -> GlossaryResponse:
    """
    用語詳細取得API.

    指定用語の詳細を取得する。

    Args:
        glossary_id: 用語ID
        db: データベースセッション

    Returns:
        用語詳細

    Raises:
        NotFoundError: 用語が見つからない場合
    """
    glossary_service = GlossaryService(db)
    glossary = await glossary_service.get_glossary(
        glossary_id, include_creator=True
    )

    return GlossaryResponse.from_glossary(glossary, include_users=True)


@router.post("/glossaries", response_model=GlossaryResponse, status_code=201)
async def create_glossary(
    data: GlossaryCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: bool = Depends(validate_csrf_token),
) -> GlossaryResponse:
    """
    用語登録API.

    新しい用語を登録する。

    Args:
        data: 用語データ
        db: データベースセッション
        current_user: 現在のユーザー

    Returns:
        作成された用語

    Raises:
        ValidationError: バリデーションエラー
        ConflictError: 同名の用語が既に存在する場合
    """
    glossary_service = GlossaryService(db)
    glossary = await glossary_service.create_glossary(
        term=data.term,
        definition=data.definition,
        user=current_user,
    )

    return GlossaryResponse.from_glossary(glossary, include_users=False)


@router.put("/glossaries/{glossary_id}", response_model=GlossaryResponse)
async def update_glossary(
    glossary_id: UUID,
    data: GlossaryUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: bool = Depends(validate_csrf_token),
) -> GlossaryResponse:
    """
    用語更新API.

    指定用語の内容を更新する。

    Args:
        glossary_id: 用語ID
        data: 更新データ
        db: データベースセッション
        current_user: 現在のユーザー

    Returns:
        更新された用語

    Raises:
        NotFoundError: 用語が見つからない場合
        ValidationError: バリデーションエラー
        ConflictError: 同名の用語が既に存在する場合
    """
    glossary_service = GlossaryService(db)
    glossary = await glossary_service.update_glossary(
        glossary_id=glossary_id,
        user=current_user,
        term=data.term,
        definition=data.definition,
    )

    return GlossaryResponse.from_glossary(glossary, include_users=True)


@router.delete("/glossaries/{glossary_id}", response_model=MessageResponse)
async def delete_glossary(
    glossary_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: bool = Depends(validate_csrf_token),
) -> MessageResponse:
    """
    用語削除API.

    指定用語を削除する。

    Args:
        glossary_id: 用語ID
        db: データベースセッション
        current_user: 現在のユーザー

    Returns:
        削除成功メッセージ

    Raises:
        NotFoundError: 用語が見つからない場合
    """
    glossary_service = GlossaryService(db)
    await glossary_service.delete_glossary(
        glossary_id=glossary_id,
        user=current_user,
    )

    return MessageResponse(message="用語を削除しました")


@router.get("/glossaries/{glossary_id}/medias")
async def get_glossary_medias(
    glossary_id: UUID,
    page: int = Query(1, ge=1, description="ページ番号"),
    page_size: int = Query(20, ge=1, le=100, description="ページサイズ"),
    db: AsyncSession = Depends(get_db),
):
    """
    用語関連メディア取得API.

    指定用語に関連するメディア一覧を取得する。
    タグ経由で紐づいたメディアを返す。

    Args:
        glossary_id: 用語ID
        page: ページ番号
        page_size: ページサイズ
        db: データベースセッション

    Returns:
        関連メディア一覧

    Raises:
        NotFoundError: 用語が見つからない場合
    """
    glossary_service = GlossaryService(db)

    # 用語存在確認
    await glossary_service.get_glossary(glossary_id)

    # 関連タグを取得
    tags = await glossary_service.get_related_tags(glossary_id)

    # タグに紐づくメディアを取得（担当Bのサービスと連携）
    # 現時点ではタグ情報のみ返す
    return {
        "glossary_id": glossary_id,
        "related_tags": [
            {"id": tag.id, "name": tag.name}
            for tag in tags
        ],
        "total": len(tags),
        "page": page,
        "page_size": page_size,
    }

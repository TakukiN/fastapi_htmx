"""
Similarity Router.

類似検索のAPIエンドポイント定義。
"""

from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.exceptions import NotFoundError, ValidationError
from app.middleware.auth import get_current_user, get_current_user_optional
from app.models.user import User
from app.schemas.similarity import (
    SimilarMediaListResponse,
    SimilarMediaResponse,
    SimilarSearchRequest,
    SimilarityScoreResponse,
    SimilarityWeightsResponse,
    TextSimilarityRequest,
    TextSimilarityResponse,
)
from app.services.media_service import MediaService
from app.services.similarity_service import SimilarityService
from app.utils.text_analyzer import TextAnalyzer

router = APIRouter(prefix="/api/search/similar", tags=["similarity"])


@router.get("/weights", response_model=SimilarityWeightsResponse)
async def get_similarity_weights(
    current_user: Optional[User] = Depends(get_current_user_optional),
) -> SimilarityWeightsResponse:
    """
    Get current similarity calculation weights.

    Args:
        current_user: Current authenticated user (optional).

    Returns:
        Similarity weights.
    """
    return SimilarityWeightsResponse(
        tag=SimilarityService.WEIGHT_TAG,
        title=SimilarityService.WEIGHT_TITLE,
        description=SimilarityService.WEIGHT_DESCRIPTION,
        comment=SimilarityService.WEIGHT_COMMENT,
    )


@router.get("/media/{media_id}", response_model=SimilarMediaListResponse)
async def find_similar_media(
    media_id: UUID,
    limit: int = Query(10, ge=1, le=50, description="取得件数"),
    min_score: float = Query(0.1, ge=0.0, le=1.0, description="最小類似度"),
    include_comments: bool = Query(False, description="コメント類似度を含める"),
    media_type: Optional[str] = Query(None, description="メディア種別フィルタ"),
    db: AsyncSession = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional),
) -> SimilarMediaListResponse:
    """
    Find media similar to a given media item.

    Args:
        media_id: Source media UUID.
        limit: Maximum number of results.
        min_score: Minimum similarity score threshold.
        include_comments: Whether to include comment similarity.
        media_type: Optional filter by media type.
        db: Database session.
        current_user: Current authenticated user (optional).

    Returns:
        List of similar media with similarity scores.
    """
    media_service = MediaService(db)
    similarity_service = SimilarityService(db)

    # Verify source media exists
    await media_service.get_media(media_id)

    # Find similar media
    results = await similarity_service.find_similar_media(
        media_id=media_id,
        limit=limit,
        min_score=min_score,
        include_comments=include_comments,
        media_type=media_type,
    )

    items = [
        SimilarMediaResponse(
            id=r.media.id,
            title=r.media.title,
            thumbnail_path=r.media.thumbnail_path,
            type=r.media.type,
            similarity=SimilarityScoreResponse(
                media_id=r.similarity.media_id,
                total_score=r.similarity.total_score,
                tag_score=r.similarity.tag_score,
                title_score=r.similarity.title_score,
                description_score=r.similarity.description_score,
                comment_score=r.similarity.comment_score,
            ),
        )
        for r in results
    ]

    return SimilarMediaListResponse(
        source_media_id=media_id,
        items=items,
        total=len(items),
    )


@router.post("", response_model=SimilarMediaListResponse)
async def search_similar(
    data: SimilarSearchRequest,
    db: AsyncSession = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional),
) -> SimilarMediaListResponse:
    """
    Search for similar media using various criteria.

    Provide at least one of: media_id, tags, or title.

    Args:
        data: Similar search request.
        db: Database session.
        current_user: Current authenticated user (optional).

    Returns:
        List of similar media with similarity scores.
    """
    if not data.media_id and not data.tags and not data.title:
        raise ValidationError(
            "media_id, tags, title のいずれかを指定してください"
        )

    similarity_service = SimilarityService(db)
    results = []
    source_id = data.media_id or UUID("00000000-0000-0000-0000-000000000000")

    if data.media_id:
        # Search by media
        media_service = MediaService(db)
        await media_service.get_media(data.media_id)

        results = await similarity_service.find_similar_media(
            media_id=data.media_id,
            limit=data.limit,
            min_score=data.min_score,
            include_comments=data.include_comments,
            media_type=data.media_type,
        )
        source_id = data.media_id

    elif data.tags:
        # Search by tags
        results = await similarity_service.find_similar_by_tags(
            tag_names=data.tags,
            limit=data.limit,
            min_score=data.min_score,
        )

    elif data.title:
        # Search by title
        results = await similarity_service.find_similar_by_title(
            title=data.title,
            limit=data.limit,
            min_score=data.min_score,
        )

    items = [
        SimilarMediaResponse(
            id=r.media.id,
            title=r.media.title,
            thumbnail_path=r.media.thumbnail_path,
            type=r.media.type,
            similarity=SimilarityScoreResponse(
                media_id=r.similarity.media_id,
                total_score=r.similarity.total_score,
                tag_score=r.similarity.tag_score,
                title_score=r.similarity.title_score,
                description_score=r.similarity.description_score,
                comment_score=r.similarity.comment_score,
            ),
        )
        for r in results
    ]

    return SimilarMediaListResponse(
        source_media_id=source_id,
        items=items,
        total=len(items),
    )


@router.get("/by-tags", response_model=SimilarMediaListResponse)
async def find_similar_by_tags(
    tags: str = Query(..., description="タグ（カンマ区切り）"),
    limit: int = Query(10, ge=1, le=50, description="取得件数"),
    min_score: float = Query(0.1, ge=0.0, le=1.0, description="最小類似度"),
    exclude_media_id: Optional[UUID] = Query(None, description="除外するメディアID"),
    db: AsyncSession = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional),
) -> SimilarMediaListResponse:
    """
    Find media similar to a given set of tags.

    Args:
        tags: Comma-separated tag names.
        limit: Maximum number of results.
        min_score: Minimum similarity score threshold.
        exclude_media_id: Optional media ID to exclude from results.
        db: Database session.
        current_user: Current authenticated user (optional).

    Returns:
        List of similar media with similarity scores.
    """
    tag_list = [t.strip() for t in tags.split(",") if t.strip()]
    if not tag_list:
        raise ValidationError("タグを指定してください")

    similarity_service = SimilarityService(db)

    results = await similarity_service.find_similar_by_tags(
        tag_names=tag_list,
        limit=limit,
        min_score=min_score,
        exclude_media_id=exclude_media_id,
    )

    items = [
        SimilarMediaResponse(
            id=r.media.id,
            title=r.media.title,
            thumbnail_path=r.media.thumbnail_path,
            type=r.media.type,
            similarity=SimilarityScoreResponse(
                media_id=r.similarity.media_id,
                total_score=r.similarity.total_score,
                tag_score=r.similarity.tag_score,
                title_score=r.similarity.title_score,
                description_score=r.similarity.description_score,
                comment_score=r.similarity.comment_score,
            ),
        )
        for r in results
    ]

    return SimilarMediaListResponse(
        source_media_id=exclude_media_id or UUID("00000000-0000-0000-0000-000000000000"),
        items=items,
        total=len(items),
    )


@router.get("/by-title", response_model=SimilarMediaListResponse)
async def find_similar_by_title(
    title: str = Query(..., min_length=1, description="検索タイトル"),
    limit: int = Query(10, ge=1, le=50, description="取得件数"),
    min_score: float = Query(0.3, ge=0.0, le=1.0, description="最小類似度"),
    exclude_media_id: Optional[UUID] = Query(None, description="除外するメディアID"),
    db: AsyncSession = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional),
) -> SimilarMediaListResponse:
    """
    Find media with similar titles.

    Args:
        title: Title to search for.
        limit: Maximum number of results.
        min_score: Minimum similarity score threshold.
        exclude_media_id: Optional media ID to exclude from results.
        db: Database session.
        current_user: Current authenticated user (optional).

    Returns:
        List of similar media with similarity scores.
    """
    similarity_service = SimilarityService(db)

    results = await similarity_service.find_similar_by_title(
        title=title,
        limit=limit,
        min_score=min_score,
        exclude_media_id=exclude_media_id,
    )

    items = [
        SimilarMediaResponse(
            id=r.media.id,
            title=r.media.title,
            thumbnail_path=r.media.thumbnail_path,
            type=r.media.type,
            similarity=SimilarityScoreResponse(
                media_id=r.similarity.media_id,
                total_score=r.similarity.total_score,
                tag_score=r.similarity.tag_score,
                title_score=r.similarity.title_score,
                description_score=r.similarity.description_score,
                comment_score=r.similarity.comment_score,
            ),
        )
        for r in results
    ]

    return SimilarMediaListResponse(
        source_media_id=exclude_media_id or UUID("00000000-0000-0000-0000-000000000000"),
        items=items,
        total=len(items),
    )


@router.post("/text", response_model=TextSimilarityResponse)
async def calculate_text_similarity(
    data: TextSimilarityRequest,
    current_user: User = Depends(get_current_user),
) -> TextSimilarityResponse:
    """
    Calculate similarity between two text strings.

    Useful for testing and debugging similarity calculations.

    Args:
        data: Text similarity request.
        current_user: Current authenticated user.

    Returns:
        Text similarity scores and extracted keywords.
    """
    analyzer = TextAnalyzer()

    # Extract keywords
    keywords_a = analyzer.extract_keywords(data.text_a)
    keywords_b = analyzer.extract_keywords(data.text_b)

    # Calculate similarities
    jaccard = analyzer.calculate_jaccard_similarity(data.text_a, data.text_b)
    levenshtein = analyzer.calculate_levenshtein_similarity(data.text_a, data.text_b)

    # Find common keywords
    common = list(set(keywords_a) & set(keywords_b))

    return TextSimilarityResponse(
        jaccard_similarity=jaccard,
        levenshtein_similarity=levenshtein,
        keywords_a=keywords_a,
        keywords_b=keywords_b,
        common_keywords=common,
    )

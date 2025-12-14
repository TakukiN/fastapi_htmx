"""
Similarity Service.

メディア間の類似度計算と類似メディア検索のサービスクラス。
"""

from dataclasses import dataclass
from typing import Optional, Sequence
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.media import Media
from app.repositories.media_repository import MediaRepository
from app.utils.text_analyzer import (
    TextAnalyzer,
    calculate_text_similarity,
    calculate_title_similarity,
)


@dataclass
class SimilarityScore:
    """類似度スコアを保持するデータクラス。"""

    media_id: UUID
    total_score: float
    tag_score: float
    title_score: float
    description_score: float
    comment_score: float


@dataclass
class SimilarMediaResult:
    """類似メディア検索結果を保持するデータクラス。"""

    media: Media
    similarity: SimilarityScore


class SimilarityService:
    """
    Service for calculating similarity between media items.

    Provides methods for finding similar media based on tags,
    titles, descriptions, and comments.
    """

    # Weight factors for different similarity components
    WEIGHT_TAG = 0.4
    WEIGHT_TITLE = 0.25
    WEIGHT_DESCRIPTION = 0.2
    WEIGHT_COMMENT = 0.15

    def __init__(self, db: AsyncSession) -> None:
        """
        Initialize SimilarityService.

        Args:
            db: Async database session.
        """
        self.db = db
        self.media_repository = MediaRepository(db)
        self.text_analyzer = TextAnalyzer()

    def calculate_tag_similarity(
        self,
        tags_a: list[str],
        tags_b: list[str],
    ) -> float:
        """
        Calculate tag similarity using Jaccard coefficient.

        Args:
            tags_a: First list of tags.
            tags_b: Second list of tags.

        Returns:
            Similarity score (0.0 to 1.0).
        """
        if not tags_a and not tags_b:
            return 0.0

        set_a = set(tag.lower() for tag in tags_a)
        set_b = set(tag.lower() for tag in tags_b)

        return self.text_analyzer.calculate_jaccard_similarity_from_sets(
            set_a, set_b
        )

    def calculate_title_similarity(
        self,
        title_a: Optional[str],
        title_b: Optional[str],
    ) -> float:
        """
        Calculate title similarity using Levenshtein distance.

        Args:
            title_a: First title.
            title_b: Second title.

        Returns:
            Similarity score (0.0 to 1.0).
        """
        if not title_a or not title_b:
            return 0.0

        return calculate_title_similarity(title_a, title_b)

    def calculate_description_similarity(
        self,
        desc_a: Optional[str],
        desc_b: Optional[str],
    ) -> float:
        """
        Calculate description similarity using Jaccard coefficient.

        Args:
            desc_a: First description.
            desc_b: Second description.

        Returns:
            Similarity score (0.0 to 1.0).
        """
        if not desc_a or not desc_b:
            return 0.0

        return calculate_text_similarity(desc_a, desc_b)

    def calculate_comment_similarity(
        self,
        comments_a: list[str],
        comments_b: list[str],
    ) -> float:
        """
        Calculate comment similarity.

        Combines all comments into text and calculates similarity.

        Args:
            comments_a: First list of comment texts.
            comments_b: Second list of comment texts.

        Returns:
            Similarity score (0.0 to 1.0).
        """
        if not comments_a and not comments_b:
            return 0.0
        if not comments_a or not comments_b:
            return 0.0

        text_a = " ".join(comments_a)
        text_b = " ".join(comments_b)

        return calculate_text_similarity(text_a, text_b)

    def calculate_total_similarity(
        self,
        tag_score: float,
        title_score: float,
        description_score: float,
        comment_score: float,
        weights: Optional[dict[str, float]] = None,
    ) -> float:
        """
        Calculate weighted total similarity score.

        Args:
            tag_score: Tag similarity score.
            title_score: Title similarity score.
            description_score: Description similarity score.
            comment_score: Comment similarity score.
            weights: Optional custom weights. Defaults to class constants.

        Returns:
            Weighted total score (0.0 to 1.0).
        """
        if weights is None:
            weights = {
                "tag": self.WEIGHT_TAG,
                "title": self.WEIGHT_TITLE,
                "description": self.WEIGHT_DESCRIPTION,
                "comment": self.WEIGHT_COMMENT,
            }

        total = (
            tag_score * weights.get("tag", self.WEIGHT_TAG)
            + title_score * weights.get("title", self.WEIGHT_TITLE)
            + description_score * weights.get("description", self.WEIGHT_DESCRIPTION)
            + comment_score * weights.get("comment", self.WEIGHT_COMMENT)
        )

        return min(total, 1.0)

    async def calculate_media_similarity(
        self,
        media_a: Media,
        media_b: Media,
        include_comments: bool = False,
    ) -> SimilarityScore:
        """
        Calculate similarity between two media items.

        Args:
            media_a: First media.
            media_b: Second media.
            include_comments: Whether to include comment similarity.

        Returns:
            SimilarityScore with component scores.
        """
        # Tag similarity
        tags_a = [tag.name for tag in (media_a.tags or [])]
        tags_b = [tag.name for tag in (media_b.tags or [])]
        tag_score = self.calculate_tag_similarity(tags_a, tags_b)

        # Title similarity
        title_score = self.calculate_title_similarity(
            media_a.title, media_b.title
        )

        # Description similarity
        description_score = self.calculate_description_similarity(
            media_a.description, media_b.description
        )

        # Comment similarity (if requested and available)
        comment_score = 0.0
        if include_comments:
            comments_a = [c.content for c in (media_a.comments or [])]
            comments_b = [c.content for c in (media_b.comments or [])]
            comment_score = self.calculate_comment_similarity(
                comments_a, comments_b
            )

        # Total score
        total_score = self.calculate_total_similarity(
            tag_score, title_score, description_score, comment_score
        )

        return SimilarityScore(
            media_id=media_b.id,
            total_score=total_score,
            tag_score=tag_score,
            title_score=title_score,
            description_score=description_score,
            comment_score=comment_score,
        )

    async def find_similar_media(
        self,
        media_id: UUID,
        limit: int = 10,
        min_score: float = 0.1,
        include_comments: bool = False,
        media_type: Optional[str] = None,
    ) -> list[SimilarMediaResult]:
        """
        Find media similar to a given media item.

        Args:
            media_id: Source media UUID.
            limit: Maximum number of results.
            min_score: Minimum similarity score threshold.
            include_comments: Whether to include comment similarity.
            media_type: Optional filter by media type.

        Returns:
            List of similar media with scores, sorted by similarity.
        """
        # Get source media with tags
        source_media = await self.media_repository.get_by_id(
            media_id, include_tags=True
        )
        if not source_media:
            return []

        # Get candidate media
        candidates = await self.media_repository.get_all(
            skip=0,
            limit=500,  # Limit candidates for performance
            media_type=media_type,
        )

        # Calculate similarity for each candidate
        results = []
        for candidate in candidates:
            # Skip self
            if candidate.id == media_id:
                continue

            # Load tags for candidate
            candidate_with_tags = await self.media_repository.get_by_id(
                candidate.id, include_tags=True
            )
            if not candidate_with_tags:
                continue

            # Calculate similarity
            score = await self.calculate_media_similarity(
                source_media,
                candidate_with_tags,
                include_comments=include_comments,
            )

            # Filter by minimum score
            if score.total_score >= min_score:
                results.append(SimilarMediaResult(
                    media=candidate_with_tags,
                    similarity=score,
                ))

        # Sort by total score descending
        results.sort(key=lambda x: x.similarity.total_score, reverse=True)

        return results[:limit]

    async def find_similar_by_tags(
        self,
        tag_names: list[str],
        limit: int = 10,
        min_score: float = 0.1,
        exclude_media_id: Optional[UUID] = None,
    ) -> list[SimilarMediaResult]:
        """
        Find media similar to a given set of tags.

        Args:
            tag_names: List of tag names to match.
            limit: Maximum number of results.
            min_score: Minimum similarity score threshold.
            exclude_media_id: Optional media ID to exclude.

        Returns:
            List of similar media with scores.
        """
        # Get media with tags
        candidates = await self.media_repository.get_all(
            skip=0,
            limit=500,
        )

        results = []
        for candidate in candidates:
            if exclude_media_id and candidate.id == exclude_media_id:
                continue

            candidate_with_tags = await self.media_repository.get_by_id(
                candidate.id, include_tags=True
            )
            if not candidate_with_tags:
                continue

            candidate_tags = [tag.name for tag in (candidate_with_tags.tags or [])]
            tag_score = self.calculate_tag_similarity(tag_names, candidate_tags)

            if tag_score >= min_score:
                results.append(SimilarMediaResult(
                    media=candidate_with_tags,
                    similarity=SimilarityScore(
                        media_id=candidate.id,
                        total_score=tag_score,
                        tag_score=tag_score,
                        title_score=0.0,
                        description_score=0.0,
                        comment_score=0.0,
                    ),
                ))

        results.sort(key=lambda x: x.similarity.total_score, reverse=True)
        return results[:limit]

    async def find_similar_by_title(
        self,
        title: str,
        limit: int = 10,
        min_score: float = 0.3,
        exclude_media_id: Optional[UUID] = None,
    ) -> list[SimilarMediaResult]:
        """
        Find media with similar titles.

        Args:
            title: Title to match.
            limit: Maximum number of results.
            min_score: Minimum similarity score threshold.
            exclude_media_id: Optional media ID to exclude.

        Returns:
            List of similar media with scores.
        """
        candidates = await self.media_repository.get_all(
            skip=0,
            limit=500,
        )

        results = []
        for candidate in candidates:
            if exclude_media_id and candidate.id == exclude_media_id:
                continue

            if not candidate.title:
                continue

            title_score = self.calculate_title_similarity(title, candidate.title)

            if title_score >= min_score:
                results.append(SimilarMediaResult(
                    media=candidate,
                    similarity=SimilarityScore(
                        media_id=candidate.id,
                        total_score=title_score,
                        tag_score=0.0,
                        title_score=title_score,
                        description_score=0.0,
                        comment_score=0.0,
                    ),
                ))

        results.sort(key=lambda x: x.similarity.total_score, reverse=True)
        return results[:limit]

    def get_weights(self) -> dict[str, float]:
        """
        Get current similarity weights.

        Returns:
            Dictionary of weight factors.
        """
        return {
            "tag": self.WEIGHT_TAG,
            "title": self.WEIGHT_TITLE,
            "description": self.WEIGHT_DESCRIPTION,
            "comment": self.WEIGHT_COMMENT,
        }

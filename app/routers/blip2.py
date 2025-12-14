"""
BLIP2 Router.

BLIP2連携のAPIエンドポイント定義。
"""

from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.exceptions import NotFoundError, ValidationError
from app.middleware.auth import get_current_user
from app.models.user import User
from app.schemas.blip2 import (
    AutoTagRequest,
    AutoTagResponse,
    BatchAutoTagRequest,
    BatchAutoTagResponse,
    BLIP2StatusResponse,
    CaptionGenerateRequest,
    CaptionGenerateResponse,
)
from app.services.blip2_service import BLIP2Service
from app.services.media_service import MediaService
from app.services.tag_service import TagService

router = APIRouter(prefix="/api/blip2", tags=["blip2"])


@router.get("/status", response_model=BLIP2StatusResponse)
async def get_blip2_status(
    current_user: User = Depends(get_current_user),
) -> BLIP2StatusResponse:
    """
    Get BLIP2 service status.

    Args:
        current_user: Current authenticated user.

    Returns:
        BLIP2 service status.
    """
    blip2_service = BLIP2Service()

    return BLIP2StatusResponse(
        enabled=blip2_service.enabled,
        model_name=blip2_service.model_name,
        device=blip2_service.device,
        model_loaded=blip2_service._model_loaded,
    )


@router.post("/caption", response_model=CaptionGenerateResponse)
async def generate_caption(
    data: CaptionGenerateRequest,
    current_user: User = Depends(get_current_user),
) -> CaptionGenerateResponse:
    """
    Generate caption for an image.

    Args:
        data: Caption generation request.
        current_user: Current authenticated user.

    Returns:
        Generated caption and tags.
    """
    blip2_service = BLIP2Service()

    result = await blip2_service.analyze_image(data.image_path)

    return CaptionGenerateResponse(
        caption=result["caption"],
        tags=result["tags"],
        tag_count=result["tag_count"],
        model=result["model"],
        enabled=result["enabled"],
    )


@router.post("/medias/{media_id}/auto-tag", response_model=AutoTagResponse)
async def auto_tag_media(
    media_id: UUID,
    data: AutoTagRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> AutoTagResponse:
    """
    Auto-generate and optionally apply tags to a media.

    Args:
        media_id: Media UUID.
        data: Auto-tag request options.
        db: Database session.
        current_user: Current authenticated user.

    Returns:
        Auto-tag result.
    """
    media_service = MediaService(db)
    tag_service = TagService(db)
    blip2_service = BLIP2Service()

    # Get media
    media = await media_service.get_media(media_id, include_tags=True)

    # Check if it's an image
    if media.type != "image":
        raise ValidationError("自動タグ付けは画像メディアのみ対応しています")

    if not media.file_path:
        raise ValidationError("ファイルパスが設定されていないメディアです")

    # Get existing tags
    existing_tags = [tag.name for tag in (media.tags or [])]
    existing_auto_tags = [
        tag.name for tag in (media.tags or []) if tag.is_auto
    ]

    # Generate caption and tags
    result = await blip2_service.analyze_image(media.file_path)
    suggested_tags = result["tags"]

    applied_tags = []

    if data.apply_tags and suggested_tags:
        # Determine which tags to apply
        if data.overwrite:
            # Remove existing auto tags first
            for tag_name in existing_auto_tags:
                tag = await tag_service.get_tag_by_name(tag_name)
                if tag:
                    await tag_service.remove_tag_from_media(media_id, tag.id)

            tags_to_apply = suggested_tags
        else:
            # Only apply new tags
            tags_to_apply = [
                tag for tag in suggested_tags
                if tag not in existing_tags
            ]

        # Apply tags
        for tag_name in tags_to_apply:
            try:
                tag = await tag_service.get_or_create_tag(
                    name=tag_name,
                    is_auto=True,
                )
                await tag_service.add_tag_to_media(media_id, tag.id)
                applied_tags.append(tag_name)
            except Exception:
                # Skip if tag application fails
                continue

        await db.commit()

    return AutoTagResponse(
        media_id=media_id,
        caption=result["caption"],
        suggested_tags=suggested_tags,
        applied_tags=applied_tags,
        existing_tags=existing_tags,
        model=result["model"],
        success=True,
        message=f"{len(applied_tags)}件のタグを適用しました" if applied_tags else "タグの適用はスキップされました",
    )


@router.post("/medias/batch-tag", response_model=BatchAutoTagResponse)
async def batch_auto_tag_medias(
    data: BatchAutoTagRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> BatchAutoTagResponse:
    """
    Batch auto-tag multiple medias.

    Args:
        data: Batch auto-tag request.
        background_tasks: Background tasks for async processing.
        db: Database session.
        current_user: Current authenticated user.

    Returns:
        Batch auto-tag results.
    """
    media_service = MediaService(db)
    tag_service = TagService(db)
    blip2_service = BLIP2Service()

    results = []
    success_count = 0
    error_count = 0

    for media_id in data.media_ids:
        try:
            # Get media
            media = await media_service.get_media(media_id, include_tags=True)

            # Check if it's an image
            if media.type != "image":
                results.append(AutoTagResponse(
                    media_id=media_id,
                    caption="",
                    suggested_tags=[],
                    applied_tags=[],
                    existing_tags=[],
                    model="",
                    success=False,
                    message="画像メディアではありません",
                ))
                error_count += 1
                continue

            if not media.file_path:
                results.append(AutoTagResponse(
                    media_id=media_id,
                    caption="",
                    suggested_tags=[],
                    applied_tags=[],
                    existing_tags=[],
                    model="",
                    success=False,
                    message="ファイルパスが設定されていません",
                ))
                error_count += 1
                continue

            # Get existing tags
            existing_tags = [tag.name for tag in (media.tags or [])]
            existing_auto_tags = [
                tag.name for tag in (media.tags or []) if tag.is_auto
            ]

            # Generate caption and tags
            result = await blip2_service.analyze_image(media.file_path)
            suggested_tags = result["tags"]

            applied_tags = []

            if data.apply_tags and suggested_tags:
                if data.overwrite:
                    for tag_name in existing_auto_tags:
                        tag = await tag_service.get_tag_by_name(tag_name)
                        if tag:
                            await tag_service.remove_tag_from_media(media_id, tag.id)
                    tags_to_apply = suggested_tags
                else:
                    tags_to_apply = [
                        tag for tag in suggested_tags
                        if tag not in existing_tags
                    ]

                for tag_name in tags_to_apply:
                    try:
                        tag = await tag_service.get_or_create_tag(
                            name=tag_name,
                            is_auto=True,
                        )
                        await tag_service.add_tag_to_media(media_id, tag.id)
                        applied_tags.append(tag_name)
                    except Exception:
                        continue

            results.append(AutoTagResponse(
                media_id=media_id,
                caption=result["caption"],
                suggested_tags=suggested_tags,
                applied_tags=applied_tags,
                existing_tags=existing_tags,
                model=result["model"],
                success=True,
                message=f"{len(applied_tags)}件のタグを適用",
            ))
            success_count += 1

        except NotFoundError:
            results.append(AutoTagResponse(
                media_id=media_id,
                caption="",
                suggested_tags=[],
                applied_tags=[],
                existing_tags=[],
                model="",
                success=False,
                message="メディアが見つかりません",
            ))
            error_count += 1

        except Exception as e:
            results.append(AutoTagResponse(
                media_id=media_id,
                caption="",
                suggested_tags=[],
                applied_tags=[],
                existing_tags=[],
                model="",
                success=False,
                message=str(e),
            ))
            error_count += 1

    await db.commit()

    return BatchAutoTagResponse(
        total=len(data.media_ids),
        success_count=success_count,
        error_count=error_count,
        results=results,
    )


@router.get("/medias/{media_id}/suggest-tags")
async def suggest_tags_for_media(
    media_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    """
    Get tag suggestions for a media without applying them.

    Args:
        media_id: Media UUID.
        db: Database session.
        current_user: Current authenticated user.

    Returns:
        Suggested tags.
    """
    media_service = MediaService(db)
    blip2_service = BLIP2Service()

    media = await media_service.get_media(media_id, include_tags=True)

    if media.type != "image":
        raise ValidationError("自動タグ付けは画像メディアのみ対応しています")

    if not media.file_path:
        raise ValidationError("ファイルパスが設定されていないメディアです")

    # Get existing tags
    existing_tags = [tag.name for tag in (media.tags or [])]

    # Generate suggestions
    result = await blip2_service.analyze_image(media.file_path)

    # Filter out existing tags
    new_suggestions = [
        tag for tag in result["tags"]
        if tag not in existing_tags
    ]

    return {
        "media_id": media_id,
        "caption": result["caption"],
        "suggested_tags": new_suggestions,
        "existing_tags": existing_tags,
        "all_suggestions": result["tags"],
        "model": result["model"],
    }

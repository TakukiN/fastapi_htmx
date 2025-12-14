"""
Report Service.

レポート関連のビジネスロジックを提供するサービスクラス。
"""

from datetime import date
from typing import Optional, Sequence
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.exceptions import AlreadyExistsError, ForbiddenError, NotFoundError
from app.models.report import Report
from app.models.report_visitor import ReportVisitor
from app.repositories.report_repository import ReportRepository


class ReportService:
    """
    Service for report-related business logic.

    Provides methods for report CRUD operations with business rules.
    """

    def __init__(self, db: AsyncSession) -> None:
        """
        Initialize ReportService.

        Args:
            db: Async database session.
        """
        self.db = db
        self.report_repository = ReportRepository(db)

    async def get_report(
        self,
        report_id: UUID,
        include_visitors: bool = False,
        include_medias: bool = False,
        include_companies: bool = False,
    ) -> Report:
        """
        Get report by ID.

        Args:
            report_id: Report UUID.
            include_visitors: Whether to include visitors.
            include_medias: Whether to include medias.
            include_companies: Whether to include companies.

        Returns:
            Report object.

        Raises:
            NotFoundError: If report not found.
        """
        report = await self.report_repository.get_by_id(
            report_id,
            include_visitors=include_visitors,
            include_medias=include_medias,
            include_companies=include_companies,
        )
        if not report:
            raise NotFoundError("レポート", str(report_id))
        return report

    async def get_report_with_relations(self, report_id: UUID) -> Report:
        """
        Get report with all relations loaded.

        Args:
            report_id: Report UUID.

        Returns:
            Report with all relations.

        Raises:
            NotFoundError: If report not found.
        """
        report = await self.report_repository.get_with_relations(report_id)
        if not report:
            raise NotFoundError("レポート", str(report_id))
        return report

    async def get_report_list(
        self,
        skip: int = 0,
        limit: int = 50,
        user_id: Optional[UUID] = None,
        company_id: Optional[UUID] = None,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
        search: Optional[str] = None,
    ) -> Sequence[Report]:
        """
        Get list of reports with filters.

        Args:
            skip: Number of records to skip.
            limit: Maximum number of records to return.
            user_id: Filter by author user ID.
            company_id: Filter by associated company ID.
            start_date: Filter by visit date (from).
            end_date: Filter by visit date (to).
            search: Search by title.

        Returns:
            Sequence of Report objects.
        """
        return await self.report_repository.get_all(
            skip=skip,
            limit=limit,
            user_id=user_id,
            company_id=company_id,
            start_date=start_date,
            end_date=end_date,
            search=search,
        )

    async def get_report_count(
        self,
        user_id: Optional[UUID] = None,
        company_id: Optional[UUID] = None,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
    ) -> int:
        """
        Get total report count.

        Args:
            user_id: Filter by author user ID.
            company_id: Filter by associated company ID.
            start_date: Filter by visit date (from).
            end_date: Filter by visit date (to).

        Returns:
            Total count.
        """
        return await self.report_repository.count(
            user_id=user_id,
            company_id=company_id,
            start_date=start_date,
            end_date=end_date,
        )

    async def create_report(
        self,
        user_id: UUID,
        title: str,
        visit_date: date,
        content: Optional[str] = None,
        visitor_ids: Optional[list[UUID]] = None,
        company_ids: Optional[list[UUID]] = None,
    ) -> Report:
        """
        Create a new report.

        Args:
            user_id: Author user ID.
            title: Report title.
            visit_date: Date of business trip.
            content: Report content.
            visitor_ids: List of visitor user IDs.
            company_ids: List of company IDs.

        Returns:
            Created Report object.
        """
        report = await self.report_repository.create(
            user_id=user_id,
            title=title,
            visit_date=visit_date,
            content=content,
        )

        # Add visitors
        if visitor_ids:
            for visitor_id in visitor_ids:
                if visitor_id != user_id:  # Don't add author as visitor
                    await self.report_repository.add_visitor(report.id, visitor_id)

        # Add companies
        if company_ids:
            for company_id in company_ids:
                await self.report_repository.add_company(report.id, company_id)

        return report

    async def update_report(
        self,
        report_id: UUID,
        current_user_id: UUID,
        is_admin: bool = False,
        title: Optional[str] = None,
        visit_date: Optional[date] = None,
        content: Optional[str] = None,
    ) -> Report:
        """
        Update report attributes.

        Args:
            report_id: Report UUID.
            current_user_id: Current user's ID.
            is_admin: Whether current user is admin.
            title: New title.
            visit_date: New visit date.
            content: New content.

        Returns:
            Updated Report object.

        Raises:
            NotFoundError: If report not found.
            ForbiddenError: If user doesn't have permission.
        """
        report = await self.get_report(report_id)

        # Check permission: owner or admin
        if report.user_id != current_user_id and not is_admin:
            raise ForbiddenError("このレポートを編集する権限がありません")

        updated_report = await self.report_repository.update(
            report_id=report_id,
            title=title,
            visit_date=visit_date,
            content=content,
        )
        if not updated_report:
            raise NotFoundError("レポート", str(report_id))
        return updated_report

    async def delete_report(
        self,
        report_id: UUID,
        current_user_id: UUID,
        is_admin: bool = False,
    ) -> bool:
        """
        Delete a report.

        Args:
            report_id: Report UUID.
            current_user_id: Current user's ID.
            is_admin: Whether current user is admin.

        Returns:
            True if deleted.

        Raises:
            NotFoundError: If report not found.
            ForbiddenError: If user doesn't have permission.
        """
        report = await self.get_report(report_id)

        # Check permission: owner or admin
        if report.user_id != current_user_id and not is_admin:
            raise ForbiddenError("このレポートを削除する権限がありません")

        return await self.report_repository.delete(report_id)

    # Visitor operations
    async def add_visitor(
        self,
        report_id: UUID,
        user_id: UUID,
        current_user_id: UUID,
        is_admin: bool = False,
    ) -> ReportVisitor:
        """
        Add a visitor to a report.

        Args:
            report_id: Report UUID.
            user_id: Visitor user ID.
            current_user_id: Current user's ID.
            is_admin: Whether current user is admin.

        Returns:
            Created ReportVisitor object.

        Raises:
            NotFoundError: If report not found.
            ForbiddenError: If user doesn't have permission.
            AlreadyExistsError: If visitor already exists.
        """
        report = await self.get_report(report_id)

        # Check permission: owner or admin
        if report.user_id != current_user_id and not is_admin:
            raise ForbiddenError("このレポートに同行者を追加する権限がありません")

        # Check if visitor already exists
        if await self.report_repository.visitor_exists(report_id, user_id):
            raise AlreadyExistsError("同行者", "レポート")

        # Don't allow adding author as visitor
        if user_id == report.user_id:
            raise AlreadyExistsError("作成者は同行者として追加できません", "")

        return await self.report_repository.add_visitor(report_id, user_id)

    async def remove_visitor(
        self,
        report_id: UUID,
        user_id: UUID,
        current_user_id: UUID,
        is_admin: bool = False,
    ) -> bool:
        """
        Remove a visitor from a report.

        Args:
            report_id: Report UUID.
            user_id: Visitor user ID.
            current_user_id: Current user's ID.
            is_admin: Whether current user is admin.

        Returns:
            True if removed.

        Raises:
            NotFoundError: If report or visitor not found.
            ForbiddenError: If user doesn't have permission.
        """
        report = await self.get_report(report_id)

        # Check permission: owner or admin
        if report.user_id != current_user_id and not is_admin:
            raise ForbiddenError("このレポートから同行者を削除する権限がありません")

        result = await self.report_repository.remove_visitor(report_id, user_id)
        if not result:
            raise NotFoundError("同行者", str(user_id))
        return result

    async def get_visitors(self, report_id: UUID) -> Sequence[ReportVisitor]:
        """
        Get all visitors for a report.

        Args:
            report_id: Report UUID.

        Returns:
            Sequence of ReportVisitor objects.

        Raises:
            NotFoundError: If report not found.
        """
        await self.get_report(report_id)
        return await self.report_repository.get_visitors(report_id)

    # Media association operations
    async def add_media(
        self,
        report_id: UUID,
        media_id: UUID,
        current_user_id: UUID,
        is_admin: bool = False,
    ) -> bool:
        """
        Associate a media with a report.

        Args:
            report_id: Report UUID.
            media_id: Media UUID.
            current_user_id: Current user's ID.
            is_admin: Whether current user is admin.

        Returns:
            True if association created.

        Raises:
            NotFoundError: If report not found.
            ForbiddenError: If user doesn't have permission.
            AlreadyExistsError: If association already exists.
        """
        report = await self.get_report(report_id)

        # Check permission: owner or admin
        if report.user_id != current_user_id and not is_admin:
            raise ForbiddenError("このレポートにメディアを追加する権限がありません")

        result = await self.report_repository.add_media(report_id, media_id)
        if not result:
            raise AlreadyExistsError("メディア紐づけ", "レポート")
        return result

    async def remove_media(
        self,
        report_id: UUID,
        media_id: UUID,
        current_user_id: UUID,
        is_admin: bool = False,
    ) -> bool:
        """
        Remove media association from a report.

        Args:
            report_id: Report UUID.
            media_id: Media UUID.
            current_user_id: Current user's ID.
            is_admin: Whether current user is admin.

        Returns:
            True if association removed.

        Raises:
            NotFoundError: If report or association not found.
            ForbiddenError: If user doesn't have permission.
        """
        report = await self.get_report(report_id)

        # Check permission: owner or admin
        if report.user_id != current_user_id and not is_admin:
            raise ForbiddenError("このレポートからメディアを削除する権限がありません")

        result = await self.report_repository.remove_media(report_id, media_id)
        if not result:
            raise NotFoundError("メディア紐づけ", str(media_id))
        return result

    # Company association operations
    async def add_company(
        self,
        report_id: UUID,
        company_id: UUID,
        current_user_id: UUID,
        is_admin: bool = False,
    ) -> bool:
        """
        Associate a company with a report.

        Args:
            report_id: Report UUID.
            company_id: Company UUID.
            current_user_id: Current user's ID.
            is_admin: Whether current user is admin.

        Returns:
            True if association created.

        Raises:
            NotFoundError: If report not found.
            ForbiddenError: If user doesn't have permission.
            AlreadyExistsError: If association already exists.
        """
        report = await self.get_report(report_id)

        # Check permission: owner or admin
        if report.user_id != current_user_id and not is_admin:
            raise ForbiddenError("このレポートに会社を追加する権限がありません")

        result = await self.report_repository.add_company(report_id, company_id)
        if not result:
            raise AlreadyExistsError("会社紐づけ", "レポート")
        return result

    async def remove_company(
        self,
        report_id: UUID,
        company_id: UUID,
        current_user_id: UUID,
        is_admin: bool = False,
    ) -> bool:
        """
        Remove company association from a report.

        Args:
            report_id: Report UUID.
            company_id: Company UUID.
            current_user_id: Current user's ID.
            is_admin: Whether current user is admin.

        Returns:
            True if association removed.

        Raises:
            NotFoundError: If report or association not found.
            ForbiddenError: If user doesn't have permission.
        """
        report = await self.get_report(report_id)

        # Check permission: owner or admin
        if report.user_id != current_user_id and not is_admin:
            raise ForbiddenError("このレポートから会社を削除する権限がありません")

        result = await self.report_repository.remove_company(report_id, company_id)
        if not result:
            raise NotFoundError("会社紐づけ", str(company_id))
        return result

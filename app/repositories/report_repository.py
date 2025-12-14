"""
Report Repository.

レポートデータへのアクセスを抽象化するリポジトリクラス。
"""

from datetime import date
from typing import Optional, Sequence
from uuid import UUID

from sqlalchemy import delete, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.media_report import MediaReport
from app.models.report import Report
from app.models.report_company import ReportCompany
from app.models.report_visitor import ReportVisitor


class ReportRepository:
    """
    Repository for Report data access.

    Provides methods for CRUD operations on Report model.
    """

    def __init__(self, db: AsyncSession) -> None:
        """
        Initialize ReportRepository.

        Args:
            db: Async database session.
        """
        self.db = db

    async def get_by_id(
        self,
        report_id: UUID,
        include_visitors: bool = False,
        include_medias: bool = False,
        include_companies: bool = False,
    ) -> Optional[Report]:
        """
        Get report by ID.

        Args:
            report_id: Report UUID.
            include_visitors: Whether to eagerly load visitors.
            include_medias: Whether to eagerly load medias.
            include_companies: Whether to eagerly load companies.

        Returns:
            Report if found, None otherwise.
        """
        query = select(Report).where(Report.id == report_id)
        if include_visitors:
            query = query.options(selectinload(Report.visitors).selectinload(ReportVisitor.user))
        if include_medias:
            query = query.options(selectinload(Report.medias))
        if include_companies:
            query = query.options(selectinload(Report.companies))
        result = await self.db.execute(query)
        return result.scalar_one_or_none()

    async def get_all(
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
        Get all reports with pagination and filters.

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
        query = select(Report)

        if user_id:
            query = query.where(Report.user_id == user_id)
        if company_id:
            query = query.where(
                Report.id.in_(
                    select(ReportCompany.report_id).where(
                        ReportCompany.company_id == company_id
                    )
                )
            )
        if start_date:
            query = query.where(Report.visit_date >= start_date)
        if end_date:
            query = query.where(Report.visit_date <= end_date)
        if search:
            query = query.where(Report.title.ilike(f"%{search}%"))

        query = query.order_by(Report.visit_date.desc()).offset(skip).limit(limit)
        result = await self.db.execute(query)
        return result.scalars().all()

    async def get_by_user_id(
        self,
        user_id: UUID,
        skip: int = 0,
        limit: int = 50,
    ) -> Sequence[Report]:
        """
        Get reports by user ID.

        Args:
            user_id: Author user ID.
            skip: Number of records to skip.
            limit: Maximum number of records to return.

        Returns:
            Sequence of Report objects.
        """
        query = (
            select(Report)
            .where(Report.user_id == user_id)
            .order_by(Report.visit_date.desc())
            .offset(skip)
            .limit(limit)
        )
        result = await self.db.execute(query)
        return result.scalars().all()

    async def count(
        self,
        user_id: Optional[UUID] = None,
        company_id: Optional[UUID] = None,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
    ) -> int:
        """
        Count total reports.

        Args:
            user_id: Filter by author user ID.
            company_id: Filter by associated company ID.
            start_date: Filter by visit date (from).
            end_date: Filter by visit date (to).

        Returns:
            Total report count.
        """
        query = select(func.count(Report.id))

        if user_id:
            query = query.where(Report.user_id == user_id)
        if company_id:
            query = query.where(
                Report.id.in_(
                    select(ReportCompany.report_id).where(
                        ReportCompany.company_id == company_id
                    )
                )
            )
        if start_date:
            query = query.where(Report.visit_date >= start_date)
        if end_date:
            query = query.where(Report.visit_date <= end_date)

        result = await self.db.execute(query)
        return result.scalar_one()

    async def create(
        self,
        user_id: UUID,
        title: str,
        visit_date: date,
        content: Optional[str] = None,
    ) -> Report:
        """
        Create a new report.

        Args:
            user_id: Author user ID.
            title: Report title.
            visit_date: Date of business trip.
            content: Report content.

        Returns:
            Created Report object.
        """
        report = Report(
            user_id=user_id,
            title=title,
            visit_date=visit_date,
            content=content,
        )
        self.db.add(report)
        await self.db.flush()
        await self.db.refresh(report)
        return report

    async def update(
        self,
        report_id: UUID,
        **kwargs,
    ) -> Optional[Report]:
        """
        Update report attributes.

        Args:
            report_id: Report UUID.
            **kwargs: Attributes to update.

        Returns:
            Updated Report if found, None otherwise.
        """
        update_data = {k: v for k, v in kwargs.items() if v is not None and k != "id"}
        if not update_data:
            return await self.get_by_id(report_id)

        await self.db.execute(
            update(Report).where(Report.id == report_id).values(**update_data)
        )
        await self.db.flush()
        return await self.get_by_id(report_id)

    async def delete(self, report_id: UUID) -> bool:
        """
        Delete a report.

        Args:
            report_id: Report UUID.

        Returns:
            True if deleted, False otherwise.
        """
        result = await self.db.execute(
            delete(Report).where(Report.id == report_id)
        )
        await self.db.flush()
        return result.rowcount > 0

    # Visitor operations
    async def add_visitor(self, report_id: UUID, user_id: UUID) -> ReportVisitor:
        """
        Add a visitor to a report.

        Args:
            report_id: Report UUID.
            user_id: Visitor user ID.

        Returns:
            Created ReportVisitor object.
        """
        visitor = ReportVisitor(report_id=report_id, user_id=user_id)
        self.db.add(visitor)
        await self.db.flush()
        await self.db.refresh(visitor)
        return visitor

    async def remove_visitor(self, report_id: UUID, user_id: UUID) -> bool:
        """
        Remove a visitor from a report.

        Args:
            report_id: Report UUID.
            user_id: Visitor user ID.

        Returns:
            True if removed, False otherwise.
        """
        result = await self.db.execute(
            delete(ReportVisitor).where(
                ReportVisitor.report_id == report_id,
                ReportVisitor.user_id == user_id,
            )
        )
        await self.db.flush()
        return result.rowcount > 0

    async def get_visitors(self, report_id: UUID) -> Sequence[ReportVisitor]:
        """
        Get all visitors for a report.

        Args:
            report_id: Report UUID.

        Returns:
            Sequence of ReportVisitor objects.
        """
        result = await self.db.execute(
            select(ReportVisitor)
            .where(ReportVisitor.report_id == report_id)
            .options(selectinload(ReportVisitor.user))
        )
        return result.scalars().all()

    async def visitor_exists(self, report_id: UUID, user_id: UUID) -> bool:
        """
        Check if visitor already exists.

        Args:
            report_id: Report UUID.
            user_id: Visitor user ID.

        Returns:
            True if exists, False otherwise.
        """
        result = await self.db.execute(
            select(func.count(ReportVisitor.id)).where(
                ReportVisitor.report_id == report_id,
                ReportVisitor.user_id == user_id,
            )
        )
        return result.scalar_one() > 0

    # Media association operations
    async def add_media(self, report_id: UUID, media_id: UUID) -> bool:
        """
        Associate a media with a report.

        Args:
            report_id: Report UUID.
            media_id: Media UUID.

        Returns:
            True if association created, False if already exists.
        """
        existing = await self.db.execute(
            select(MediaReport).where(
                MediaReport.report_id == report_id,
                MediaReport.media_id == media_id,
            )
        )
        if existing.scalar_one_or_none():
            return False

        association = MediaReport(report_id=report_id, media_id=media_id)
        self.db.add(association)
        await self.db.flush()
        return True

    async def remove_media(self, report_id: UUID, media_id: UUID) -> bool:
        """
        Remove media association from a report.

        Args:
            report_id: Report UUID.
            media_id: Media UUID.

        Returns:
            True if association removed, False otherwise.
        """
        result = await self.db.execute(
            delete(MediaReport).where(
                MediaReport.report_id == report_id,
                MediaReport.media_id == media_id,
            )
        )
        await self.db.flush()
        return result.rowcount > 0

    # Company association operations
    async def add_company(self, report_id: UUID, company_id: UUID) -> bool:
        """
        Associate a company with a report.

        Args:
            report_id: Report UUID.
            company_id: Company UUID.

        Returns:
            True if association created, False if already exists.
        """
        existing = await self.db.execute(
            select(ReportCompany).where(
                ReportCompany.report_id == report_id,
                ReportCompany.company_id == company_id,
            )
        )
        if existing.scalar_one_or_none():
            return False

        association = ReportCompany(report_id=report_id, company_id=company_id)
        self.db.add(association)
        await self.db.flush()
        return True

    async def remove_company(self, report_id: UUID, company_id: UUID) -> bool:
        """
        Remove company association from a report.

        Args:
            report_id: Report UUID.
            company_id: Company UUID.

        Returns:
            True if association removed, False otherwise.
        """
        result = await self.db.execute(
            delete(ReportCompany).where(
                ReportCompany.report_id == report_id,
                ReportCompany.company_id == company_id,
            )
        )
        await self.db.flush()
        return result.rowcount > 0

    async def get_with_relations(
        self,
        report_id: UUID,
    ) -> Optional[Report]:
        """
        Get report with all relations loaded.

        Args:
            report_id: Report UUID.

        Returns:
            Report with visitors, medias, companies loaded.
        """
        query = (
            select(Report)
            .where(Report.id == report_id)
            .options(
                selectinload(Report.visitors).selectinload(ReportVisitor.user),
                selectinload(Report.medias),
                selectinload(Report.companies),
                selectinload(Report.user),
            )
        )
        result = await self.db.execute(query)
        return result.scalar_one_or_none()

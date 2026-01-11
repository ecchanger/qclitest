import logging
from datetime import datetime, timedelta
from typing import Optional

from sqlalchemy import func, and_
from sqlalchemy.orm import Session

from app.models.email import Email, EmailStatus
from app.models.tracking import TrackingEvent, EventType
from app.schemas.stats import DashboardStats, SendRateItem, BounceRateStats, EngagementStats

logger = logging.getLogger(__name__)


class StatsService:
    def __init__(self, db: Session):
        self.db = db

    def get_overall_stats(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
    ) -> DashboardStats:
        """Get overall email statistics."""
        if not start_date:
            start_date = datetime.utcnow() - timedelta(days=30)
        if not end_date:
            end_date = datetime.utcnow()

        base_query = self.db.query(Email).filter(
            Email.created_at >= start_date,
            Email.created_at <= end_date,
        )

        total_sent = base_query.filter(Email.status.in_([
            EmailStatus.SENT, EmailStatus.BOUNCED
        ])).count()
        
        delivered = base_query.filter(Email.status == EmailStatus.SENT).count()
        bounced = base_query.filter(Email.status == EmailStatus.BOUNCED).count()
        failed = base_query.filter(Email.status == EmailStatus.FAILED).count()

        sent_email_ids = [e.id for e in base_query.filter(Email.status.in_([
            EmailStatus.SENT, EmailStatus.BOUNCED
        ])).all()]

        opened = 0
        clicked = 0
        if sent_email_ids:
            opened = self.db.query(func.count(func.distinct(TrackingEvent.email_id))).filter(
                TrackingEvent.email_id.in_(sent_email_ids),
                TrackingEvent.event_type == EventType.OPENED,
            ).scalar() or 0

            clicked = self.db.query(func.count(func.distinct(TrackingEvent.email_id))).filter(
                TrackingEvent.email_id.in_(sent_email_ids),
                TrackingEvent.event_type == EventType.CLICKED,
            ).scalar() or 0

        delivery_rate = (delivered / total_sent * 100) if total_sent > 0 else 0
        bounce_rate = (bounced / total_sent * 100) if total_sent > 0 else 0
        open_rate = (opened / delivered * 100) if delivered > 0 else 0
        click_rate = (clicked / opened * 100) if opened > 0 else 0

        return DashboardStats(
            total_sent=total_sent,
            delivered=delivered,
            bounced=bounced,
            opened=opened,
            clicked=clicked,
            failed=failed,
            delivery_rate=round(delivery_rate, 2),
            bounce_rate=round(bounce_rate, 2),
            open_rate=round(open_rate, 2),
            click_rate=round(click_rate, 2),
        )

    def get_send_rates(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        interval: str = "day",
    ) -> list[SendRateItem]:
        """Get send rates over time."""
        if not start_date:
            start_date = datetime.utcnow() - timedelta(days=30)
        if not end_date:
            end_date = datetime.utcnow()

        if interval == "hour":
            date_trunc = func.strftime("%Y-%m-%d %H:00:00", Email.created_at)
        elif interval == "week":
            date_trunc = func.strftime("%Y-%W", Email.created_at)
        else:
            date_trunc = func.strftime("%Y-%m-%d", Email.created_at)

        results = self.db.query(
            date_trunc.label("period"),
            func.count(Email.id).label("count")
        ).filter(
            Email.created_at >= start_date,
            Email.created_at <= end_date,
            Email.status.in_([EmailStatus.SENT, EmailStatus.BOUNCED, EmailStatus.FAILED])
        ).group_by("period").order_by("period").all()

        return [
            SendRateItem(
                timestamp=datetime.strptime(r.period, "%Y-%m-%d") if interval == "day" else datetime.now(),
                count=r.count
            )
            for r in results
        ]

    def get_bounce_rates(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
    ) -> BounceRateStats:
        """Get bounce statistics."""
        if not start_date:
            start_date = datetime.utcnow() - timedelta(days=30)
        if not end_date:
            end_date = datetime.utcnow()

        bounce_events = self.db.query(TrackingEvent).join(Email).filter(
            Email.created_at >= start_date,
            Email.created_at <= end_date,
            TrackingEvent.event_type == EventType.BOUNCED,
        ).all()

        total_bounces = len(bounce_events)
        hard_bounces = 0
        soft_bounces = 0
        by_provider = {}

        for event in bounce_events:
            event_data = event.event_data or {}
            bounce_type = event_data.get("bounce_type", "unknown")
            
            if bounce_type in ["hard", "permanent"]:
                hard_bounces += 1
            else:
                soft_bounces += 1

            if event.email and event.email.provider_used:
                provider = event.email.provider_used
                by_provider[provider] = by_provider.get(provider, 0) + 1

        return BounceRateStats(
            total_bounces=total_bounces,
            hard_bounces=hard_bounces,
            soft_bounces=soft_bounces,
            by_provider=by_provider,
        )

    def get_engagement_metrics(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
    ) -> EngagementStats:
        """Get engagement metrics over time."""
        if not start_date:
            start_date = datetime.utcnow() - timedelta(days=30)
        if not end_date:
            end_date = datetime.utcnow()

        date_trunc = func.strftime("%Y-%m-%d", TrackingEvent.timestamp)

        open_results = self.db.query(
            date_trunc.label("date"),
            func.count(func.distinct(TrackingEvent.email_id)).label("count")
        ).filter(
            TrackingEvent.timestamp >= start_date,
            TrackingEvent.timestamp <= end_date,
            TrackingEvent.event_type == EventType.OPENED,
        ).group_by("date").order_by("date").all()

        click_results = self.db.query(
            date_trunc.label("date"),
            func.count(func.distinct(TrackingEvent.email_id)).label("count")
        ).filter(
            TrackingEvent.timestamp >= start_date,
            TrackingEvent.timestamp <= end_date,
            TrackingEvent.event_type == EventType.CLICKED,
        ).group_by("date").order_by("date").all()

        return EngagementStats(
            open_rate_timeline=[{"date": r.date, "count": r.count} for r in open_results],
            click_rate_timeline=[{"date": r.date, "count": r.count} for r in click_results],
        )

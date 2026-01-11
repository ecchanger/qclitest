from typing import Optional
from datetime import datetime

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.stats import DashboardStats, SendRateItem, BounceRateStats, EngagementStats
from app.services.stats_service import StatsService

router = APIRouter()


@router.get("/stats", response_model=DashboardStats)
def get_overall_stats(
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    db: Session = Depends(get_db),
):
    """Get overall email statistics."""
    service = StatsService(db)
    return service.get_overall_stats(start_date=start_date, end_date=end_date)


@router.get("/send-rates", response_model=list[SendRateItem])
def get_send_rates(
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    interval: str = Query("day", regex="^(hour|day|week)$"),
    db: Session = Depends(get_db),
):
    """Get send rates over time."""
    service = StatsService(db)
    return service.get_send_rates(
        start_date=start_date,
        end_date=end_date,
        interval=interval,
    )


@router.get("/bounce-rates", response_model=BounceRateStats)
def get_bounce_rates(
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    db: Session = Depends(get_db),
):
    """Get bounce statistics."""
    service = StatsService(db)
    return service.get_bounce_rates(start_date=start_date, end_date=end_date)


@router.get("/engagement", response_model=EngagementStats)
def get_engagement_metrics(
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    db: Session = Depends(get_db),
):
    """Get engagement metrics (opens, clicks) over time."""
    service = StatsService(db)
    return service.get_engagement_metrics(start_date=start_date, end_date=end_date)

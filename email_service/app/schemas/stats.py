from pydantic import BaseModel
from datetime import datetime


class DashboardStats(BaseModel):
    total_sent: int
    delivered: int
    bounced: int
    opened: int
    clicked: int
    failed: int
    delivery_rate: float
    bounce_rate: float
    open_rate: float
    click_rate: float


class SendRateItem(BaseModel):
    timestamp: datetime
    count: int


class BounceRateStats(BaseModel):
    total_bounces: int
    hard_bounces: int
    soft_bounces: int
    by_provider: dict


class EngagementStats(BaseModel):
    open_rate_timeline: list[dict]
    click_rate_timeline: list[dict]

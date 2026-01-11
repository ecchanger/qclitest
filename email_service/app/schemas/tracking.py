from pydantic import BaseModel
from typing import Optional
from datetime import datetime
from app.models.tracking import EventType


class TrackingEventResponse(BaseModel):
    id: int
    email_id: int
    event_type: EventType
    event_data: Optional[dict]
    ip_address: Optional[str]
    user_agent: Optional[str]
    timestamp: datetime

    class Config:
        from_attributes = True

import logging
from typing import Optional
from datetime import datetime

import jwt
from sqlalchemy.orm import Session

from app.models.tracking import TrackingEvent, EventType
from app.models.email import Email, EmailStatus
from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


class TrackingService:
    def __init__(self, db: Session):
        self.db = db

    def generate_tracking_token(self, email_id: int) -> str:
        """Generate a JWT token for tracking."""
        payload = {
            "email_id": email_id,
            "type": "tracking",
        }
        return jwt.encode(payload, settings.secret_key, algorithm="HS256")

    def decode_tracking_token(self, token: str) -> Optional[int]:
        """Decode tracking token and return email_id."""
        try:
            payload = jwt.decode(token, settings.secret_key, algorithms=["HS256"])
            if payload.get("type") == "tracking":
                return payload.get("email_id")
        except jwt.InvalidTokenError as e:
            logger.warning(f"Invalid tracking token: {e}")
        return None

    def generate_tracking_pixel_url(self, email_id: int) -> str:
        """Generate full URL for tracking pixel."""
        token = self.generate_tracking_token(email_id)
        return f"{settings.email_tracking_domain}/api/v1/track/open/{token}"

    def inject_tracking_pixel(self, html_body: str, email_id: int) -> str:
        """Inject tracking pixel into HTML body."""
        pixel_url = self.generate_tracking_pixel_url(email_id)
        pixel_html = f'<img src="{pixel_url}" width="1" height="1" alt="" style="display:none;"/>'
        
        if "</body>" in html_body.lower():
            return html_body.replace("</body>", f"{pixel_html}</body>")
        else:
            return html_body + pixel_html

    def record_event(
        self,
        email_id: int,
        event_type: EventType,
        event_data: Optional[dict] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
    ) -> TrackingEvent:
        """Record a tracking event."""
        event = TrackingEvent(
            email_id=email_id,
            event_type=event_type,
            event_data=event_data,
            ip_address=ip_address,
            user_agent=user_agent,
        )
        self.db.add(event)
        
        email = self.db.query(Email).filter(Email.id == email_id).first()
        if email:
            if event_type == EventType.BOUNCED:
                email.status = EmailStatus.BOUNCED
            elif event_type == EventType.DELIVERED and email.status == EmailStatus.SENDING:
                email.status = EmailStatus.SENT
        
        self.db.commit()
        self.db.refresh(event)
        
        logger.info(f"Recorded {event_type.value} event for email {email_id}")
        return event

    def record_open(
        self,
        email_id: int,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
    ) -> Optional[TrackingEvent]:
        """Record email open event (deduplicated)."""
        existing = self.db.query(TrackingEvent).filter(
            TrackingEvent.email_id == email_id,
            TrackingEvent.event_type == EventType.OPENED
        ).first()
        
        if existing:
            existing.timestamp = datetime.utcnow()
            self.db.commit()
            logger.info(f"Updated open event for email {email_id}")
            return existing
        
        return self.record_event(
            email_id=email_id,
            event_type=EventType.OPENED,
            ip_address=ip_address,
            user_agent=user_agent,
        )

    def get_events_for_email(self, email_id: int) -> list[TrackingEvent]:
        """Get all tracking events for an email."""
        return self.db.query(TrackingEvent).filter(
            TrackingEvent.email_id == email_id
        ).order_by(TrackingEvent.timestamp.desc()).all()

    @staticmethod
    def get_tracking_pixel_bytes() -> bytes:
        """Return a 1x1 transparent GIF."""
        return bytes([
            0x47, 0x49, 0x46, 0x38, 0x39, 0x61, 0x01, 0x00,
            0x01, 0x00, 0x80, 0x00, 0x00, 0xff, 0xff, 0xff,
            0x00, 0x00, 0x00, 0x21, 0xf9, 0x04, 0x01, 0x00,
            0x00, 0x00, 0x00, 0x2c, 0x00, 0x00, 0x00, 0x00,
            0x01, 0x00, 0x01, 0x00, 0x00, 0x02, 0x02, 0x44,
            0x01, 0x00, 0x3b
        ])

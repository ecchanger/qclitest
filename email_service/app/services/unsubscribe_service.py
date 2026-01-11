import logging
from typing import Optional

import jwt
from sqlalchemy.orm import Session

from app.models.unsubscribe import Unsubscribe
from app.models.tracking import TrackingEvent, EventType
from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


class UnsubscribeService:
    def __init__(self, db: Session):
        self.db = db

    def is_unsubscribed(self, email: str) -> bool:
        """Check if email is in unsubscribe list."""
        return self.db.query(Unsubscribe).filter(
            Unsubscribe.email == email.lower()
        ).first() is not None

    def unsubscribe(
        self,
        email: str,
        reason: Optional[str] = None,
        ip_address: Optional[str] = None,
    ) -> Unsubscribe:
        """Add email to unsubscribe list."""
        email_lower = email.lower()
        
        existing = self.db.query(Unsubscribe).filter(
            Unsubscribe.email == email_lower
        ).first()
        
        if existing:
            logger.info(f"Email already unsubscribed: {email_lower}")
            return existing

        unsubscribe = Unsubscribe(
            email=email_lower,
            reason=reason,
            ip_address=ip_address,
        )
        self.db.add(unsubscribe)
        self.db.commit()
        self.db.refresh(unsubscribe)
        
        logger.info(f"Unsubscribed: {email_lower}")
        return unsubscribe

    def generate_unsubscribe_token(self, email: str) -> str:
        """Generate a signed token containing the email address."""
        payload = {
            "email": email.lower(),
            "type": "unsubscribe",
        }
        return jwt.encode(payload, settings.secret_key, algorithm="HS256")

    def decode_unsubscribe_token(self, token: str) -> Optional[str]:
        """Decode unsubscribe token and return email address."""
        try:
            payload = jwt.decode(token, settings.secret_key, algorithms=["HS256"])
            if payload.get("type") == "unsubscribe":
                return payload.get("email")
        except jwt.InvalidTokenError as e:
            logger.warning(f"Invalid unsubscribe token: {e}")
        return None

    def generate_unsubscribe_link(self, email: str) -> str:
        """Generate full unsubscribe URL."""
        token = self.generate_unsubscribe_token(email)
        return f"{settings.email_tracking_domain}/api/v1/unsubscribe/{token}"

    def inject_unsubscribe_link(self, html_body: str, email: str) -> str:
        """Inject unsubscribe link into HTML body for marketing emails."""
        link = self.generate_unsubscribe_link(email)
        unsubscribe_html = f'''
        <div style="margin-top: 20px; padding-top: 20px; border-top: 1px solid #eee; text-align: center; font-size: 12px; color: #666;">
            <p>You received this email because you subscribed to our mailing list.</p>
            <p><a href="{link}" style="color: #666;">Unsubscribe</a></p>
        </div>
        '''
        
        if "</body>" in html_body.lower():
            return html_body.replace("</body>", f"{unsubscribe_html}</body>")
        else:
            return html_body + unsubscribe_html

    def list_unsubscribes(self, skip: int = 0, limit: int = 100) -> list[Unsubscribe]:
        """List all unsubscribed emails."""
        return self.db.query(Unsubscribe).offset(skip).limit(limit).all()

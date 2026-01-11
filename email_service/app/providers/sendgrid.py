import logging
from typing import Optional

from sendgrid import SendGridAPIClient
from sendgrid.helpers.mail import Mail, Email, To, Content

from app.providers.base import BaseEmailProvider, SendResult
from app.config import get_settings

logger = logging.getLogger(__name__)


class SendGridProvider(BaseEmailProvider):
    def __init__(self):
        settings = get_settings()
        self.api_key = settings.sendgrid_api_key
        self.from_email = settings.sendgrid_from_email
        self.from_name = settings.sendgrid_from_name
        self.client = SendGridAPIClient(self.api_key) if self.api_key else None

    def send(
        self,
        to_email: str,
        subject: str,
        html_body: str,
        text_body: Optional[str] = None,
        from_email: Optional[str] = None,
        from_name: Optional[str] = None,
    ) -> SendResult:
        if not self.client:
            return SendResult(success=False, error="SendGrid API key not configured")

        try:
            message = Mail(
                from_email=Email(from_email or self.from_email, from_name or self.from_name),
                to_emails=To(to_email),
                subject=subject,
                html_content=Content("text/html", html_body),
            )
            
            if text_body:
                message.add_content(Content("text/plain", text_body))

            response = self.client.send(message)
            
            message_id = response.headers.get("X-Message-Id", "")
            
            if response.status_code in (200, 201, 202):
                logger.info(f"SendGrid: Email sent to {to_email}, message_id={message_id}")
                return SendResult(success=True, message_id=message_id)
            else:
                error = f"SendGrid returned status {response.status_code}"
                logger.error(f"SendGrid: Failed to send to {to_email}: {error}")
                return SendResult(success=False, error=error)

        except Exception as e:
            error = str(e)
            logger.error(f"SendGrid: Exception sending to {to_email}: {error}")
            return SendResult(success=False, error=error)

    def verify_webhook_signature(self, payload: bytes, signature: str) -> bool:
        # In production, implement proper signature verification
        # using sendgrid.helpers.eventwebhook
        return True

    def parse_webhook_event(self, payload: dict) -> tuple[str, str, dict]:
        """
        Parse SendGrid webhook event.
        SendGrid events: processed, dropped, delivered, deferred, bounce, open, click, etc.
        """
        event_type = payload.get("event", "unknown")
        message_id = payload.get("sg_message_id", "").split(".")[0]
        
        event_mapping = {
            "delivered": "delivered",
            "open": "opened",
            "click": "clicked",
            "bounce": "bounced",
            "dropped": "failed",
            "spamreport": "complained",
        }
        
        normalized_type = event_mapping.get(event_type, event_type)
        
        event_data = {
            "original_event": event_type,
            "timestamp": payload.get("timestamp"),
            "email": payload.get("email"),
            "reason": payload.get("reason"),
            "bounce_type": payload.get("type"),
        }
        
        return normalized_type, message_id, event_data

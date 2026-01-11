import logging
import hashlib
import hmac
from typing import Optional

import requests

from app.providers.base import BaseEmailProvider, SendResult
from app.config import get_settings

logger = logging.getLogger(__name__)


class MailgunProvider(BaseEmailProvider):
    def __init__(self):
        settings = get_settings()
        self.api_key = settings.mailgun_api_key
        self.domain = settings.mailgun_domain
        self.from_email = settings.mailgun_from_email
        self.base_url = f"https://api.mailgun.net/v3/{self.domain}"

    def send(
        self,
        to_email: str,
        subject: str,
        html_body: str,
        text_body: Optional[str] = None,
        from_email: Optional[str] = None,
        from_name: Optional[str] = None,
    ) -> SendResult:
        if not self.api_key or not self.domain:
            return SendResult(success=False, error="Mailgun API key or domain not configured")

        try:
            sender = from_email or self.from_email
            if from_name:
                sender = f"{from_name} <{sender}>"

            data = {
                "from": sender,
                "to": to_email,
                "subject": subject,
                "html": html_body,
            }
            
            if text_body:
                data["text"] = text_body

            response = requests.post(
                f"{self.base_url}/messages",
                auth=("api", self.api_key),
                data=data,
                timeout=30,
            )

            if response.status_code == 200:
                result = response.json()
                message_id = result.get("id", "").strip("<>")
                logger.info(f"Mailgun: Email sent to {to_email}, message_id={message_id}")
                return SendResult(success=True, message_id=message_id)
            else:
                error = f"Mailgun returned status {response.status_code}: {response.text}"
                logger.error(f"Mailgun: Failed to send to {to_email}: {error}")
                return SendResult(success=False, error=error)

        except Exception as e:
            error = str(e)
            logger.error(f"Mailgun: Exception sending to {to_email}: {error}")
            return SendResult(success=False, error=error)

    def verify_webhook_signature(self, payload: bytes, signature: str) -> bool:
        # In production, verify using HMAC
        return True

    def parse_webhook_event(self, payload: dict) -> tuple[str, str, dict]:
        """
        Parse Mailgun webhook event.
        Mailgun events: delivered, opened, clicked, bounced, complained, etc.
        """
        event_data_raw = payload.get("event-data", payload)
        event_type = event_data_raw.get("event", "unknown")
        
        message_headers = event_data_raw.get("message", {}).get("headers", {})
        message_id = message_headers.get("message-id", "")
        
        event_mapping = {
            "delivered": "delivered",
            "opened": "opened",
            "clicked": "clicked",
            "bounced": "bounced",
            "failed": "failed",
            "complained": "complained",
        }
        
        normalized_type = event_mapping.get(event_type, event_type)
        
        event_data = {
            "original_event": event_type,
            "timestamp": event_data_raw.get("timestamp"),
            "recipient": event_data_raw.get("recipient"),
            "reason": event_data_raw.get("reason"),
            "delivery_status": event_data_raw.get("delivery-status", {}),
        }
        
        return normalized_type, message_id, event_data

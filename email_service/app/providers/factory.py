import logging
from functools import lru_cache
from typing import Optional

from app.providers.base import BaseEmailProvider, SendResult
from app.providers.sendgrid import SendGridProvider
from app.providers.mailgun import MailgunProvider
from app.config import get_settings

logger = logging.getLogger(__name__)


class ProviderFactory:
    def __init__(self):
        settings = get_settings()
        self.primary_provider_name = settings.email_primary_provider
        self._providers: dict[str, BaseEmailProvider] = {}

    def _get_provider(self, name: str) -> Optional[BaseEmailProvider]:
        if name not in self._providers:
            if name == "sendgrid":
                self._providers[name] = SendGridProvider()
            elif name == "mailgun":
                self._providers[name] = MailgunProvider()
        return self._providers.get(name)

    def get_primary_provider(self) -> BaseEmailProvider:
        provider = self._get_provider(self.primary_provider_name)
        if not provider:
            raise ValueError(f"Unknown primary provider: {self.primary_provider_name}")
        return provider

    def get_fallback_provider(self) -> Optional[BaseEmailProvider]:
        fallback_name = "mailgun" if self.primary_provider_name == "sendgrid" else "sendgrid"
        return self._get_provider(fallback_name)

    def get_provider_by_name(self, name: str) -> Optional[BaseEmailProvider]:
        return self._get_provider(name)

    def send_with_fallback(
        self,
        to_email: str,
        subject: str,
        html_body: str,
        text_body: Optional[str] = None,
        from_email: Optional[str] = None,
        from_name: Optional[str] = None,
    ) -> tuple[bool, str, Optional[str], Optional[str]]:
        """
        Send email with fallback to secondary provider.
        Returns: (success, provider_used, message_id, error)
        """
        primary = self.get_primary_provider()
        
        logger.info(f"Attempting to send via primary provider: {self.primary_provider_name}")
        result = primary.send(to_email, subject, html_body, text_body, from_email, from_name)
        
        if result.success:
            return True, self.primary_provider_name, result.message_id, None

        logger.warning(f"Primary provider failed: {result.error}. Trying fallback...")
        
        fallback = self.get_fallback_provider()
        if not fallback:
            return False, self.primary_provider_name, None, result.error

        fallback_name = "mailgun" if self.primary_provider_name == "sendgrid" else "sendgrid"
        logger.info(f"Attempting to send via fallback provider: {fallback_name}")
        
        fallback_result = fallback.send(to_email, subject, html_body, text_body, from_email, from_name)
        
        if fallback_result.success:
            return True, fallback_name, fallback_result.message_id, None

        combined_error = f"Primary ({self.primary_provider_name}): {result.error}; Fallback ({fallback_name}): {fallback_result.error}"
        return False, "", None, combined_error


@lru_cache
def get_provider_factory() -> ProviderFactory:
    return ProviderFactory()

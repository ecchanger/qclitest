import logging
from typing import Optional
from datetime import datetime
import uuid

from sqlalchemy.orm import Session
from redis import Redis
from rq import Queue

from app.models.email import Email, EmailStatus
from app.models.template import EmailTemplate
from app.schemas.email import EmailCreate, BulkEmailRequest, BulkRecipient
from app.services.template_service import TemplateService
from app.services.tracking_service import TrackingService
from app.services.unsubscribe_service import UnsubscribeService
from app.providers.factory import get_provider_factory
from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


class EmailService:
    def __init__(self, db: Session):
        self.db = db
        self.template_service = TemplateService(db)
        self.tracking_service = TrackingService(db)
        self.unsubscribe_service = UnsubscribeService(db)
        self.provider_factory = get_provider_factory()

    def create_email(
        self,
        recipient_email: str,
        recipient_name: Optional[str],
        subject: str,
        html_body: str,
        text_body: Optional[str] = None,
        template_id: Optional[int] = None,
        template_variables: Optional[dict] = None,
        is_marketing: bool = False,
    ) -> Email:
        """Create an email record in the database."""
        email = Email(
            recipient_email=recipient_email,
            recipient_name=recipient_name,
            subject=subject,
            html_body=html_body,
            text_body=text_body,
            template_id=template_id,
            template_variables=template_variables,
            is_marketing=is_marketing,
            status=EmailStatus.PENDING,
        )
        self.db.add(email)
        self.db.commit()
        self.db.refresh(email)
        return email

    def prepare_email_content(
        self,
        email_data: EmailCreate,
    ) -> tuple[str, str, Optional[str]]:
        """Prepare email content from request data or template."""
        if email_data.template_id:
            subject, html_body, text_body = self.template_service.render(
                email_data.template_id,
                email_data.template_variables or {}
            )
            if subject is None:
                raise ValueError(f"Template {email_data.template_id} not found")
        else:
            if not email_data.subject or not email_data.html_body:
                raise ValueError("Either template_id or subject+html_body required")
            subject = email_data.subject
            html_body = email_data.html_body
            text_body = email_data.text_body

        return subject, html_body, text_body

    def send_email(self, email_data: EmailCreate, queue: bool = True) -> Email:
        """
        Create and optionally queue an email for sending.
        """
        if email_data.is_marketing and self.unsubscribe_service.is_unsubscribed(email_data.recipient_email):
            raise ValueError(f"Recipient {email_data.recipient_email} has unsubscribed")

        subject, html_body, text_body = self.prepare_email_content(email_data)

        email = self.create_email(
            recipient_email=email_data.recipient_email,
            recipient_name=email_data.recipient_name,
            subject=subject,
            html_body=html_body,
            text_body=text_body,
            template_id=email_data.template_id,
            template_variables=email_data.template_variables,
            is_marketing=email_data.is_marketing,
        )

        html_body = self.tracking_service.inject_tracking_pixel(html_body, email.id)
        
        if email_data.is_marketing:
            html_body = self.unsubscribe_service.inject_unsubscribe_link(
                html_body, email_data.recipient_email
            )
        
        email.html_body = html_body
        self.db.commit()

        if queue:
            email.status = EmailStatus.QUEUED
            self.db.commit()
            self._enqueue_email(email.id)
        else:
            self._send_email_immediate(email.id)

        return email

    def _enqueue_email(self, email_id: int):
        """Enqueue email for background processing."""
        try:
            redis_conn = Redis.from_url(settings.redis_url)
            q = Queue("emails", connection=redis_conn)
            q.enqueue("app.workers.email_worker.send_single_email", email_id)
            logger.info(f"Enqueued email {email_id} for sending")
        except Exception as e:
            logger.error(f"Failed to enqueue email {email_id}: {e}")
            self._send_email_immediate(email_id)

    def _send_email_immediate(self, email_id: int) -> bool:
        """Send email immediately using provider with fallback."""
        email = self.db.query(Email).filter(Email.id == email_id).first()
        if not email:
            logger.error(f"Email {email_id} not found")
            return False

        email.status = EmailStatus.SENDING
        self.db.commit()

        success, provider_used, message_id, error = self.provider_factory.send_with_fallback(
            to_email=email.recipient_email,
            subject=email.subject,
            html_body=email.html_body,
            text_body=email.text_body,
        )

        if success:
            email.status = EmailStatus.SENT
            email.provider_used = provider_used
            email.provider_message_id = message_id
            email.sent_at = datetime.utcnow()
            logger.info(f"Email {email_id} sent via {provider_used}")
        else:
            email.status = EmailStatus.FAILED
            email.error_message = error
            logger.error(f"Email {email_id} failed: {error}")

        self.db.commit()
        return success

    def send_email_immediate(self, email_id: int) -> bool:
        """Public method for worker to call."""
        return self._send_email_immediate(email_id)

    def send_bulk_emails(self, bulk_request: BulkEmailRequest) -> tuple[str, int, int, int]:
        """
        Queue bulk emails for sending.
        Returns: (job_id, total_recipients, queued_count, skipped_unsubscribed)
        """
        job_id = str(uuid.uuid4())
        email_ids = []
        skipped = 0

        for recipient in bulk_request.recipients:
            if bulk_request.is_marketing and self.unsubscribe_service.is_unsubscribed(recipient.email):
                skipped += 1
                continue

            variables = recipient.variables or {}
            
            email_data = EmailCreate(
                recipient_email=recipient.email,
                recipient_name=recipient.name,
                template_id=bulk_request.template_id,
                template_variables=variables,
                subject=bulk_request.subject,
                html_body=bulk_request.html_body,
                is_marketing=bulk_request.is_marketing,
            )

            try:
                subject, html_body, text_body = self.prepare_email_content(email_data)
                
                email = self.create_email(
                    recipient_email=recipient.email,
                    recipient_name=recipient.name,
                    subject=subject,
                    html_body=html_body,
                    text_body=text_body,
                    template_id=bulk_request.template_id,
                    template_variables=variables,
                    is_marketing=bulk_request.is_marketing,
                )
                
                html_body = self.tracking_service.inject_tracking_pixel(html_body, email.id)
                if bulk_request.is_marketing:
                    html_body = self.unsubscribe_service.inject_unsubscribe_link(
                        html_body, recipient.email
                    )
                email.html_body = html_body
                email.status = EmailStatus.QUEUED
                
                email_ids.append(email.id)
            except Exception as e:
                logger.error(f"Failed to create email for {recipient.email}: {e}")
                skipped += 1

        self.db.commit()

        if email_ids:
            self._enqueue_bulk_emails(job_id, email_ids)

        return job_id, len(bulk_request.recipients), len(email_ids), skipped

    def _enqueue_bulk_emails(self, job_id: str, email_ids: list[int]):
        """Enqueue bulk emails in batches."""
        try:
            redis_conn = Redis.from_url(settings.redis_url)
            q = Queue("bulk-emails", connection=redis_conn)
            
            batch_size = settings.bulk_batch_size
            for i in range(0, len(email_ids), batch_size):
                batch = email_ids[i:i + batch_size]
                q.enqueue("app.workers.email_worker.send_bulk_email_batch", batch)
            
            logger.info(f"Enqueued {len(email_ids)} emails in {(len(email_ids) + batch_size - 1) // batch_size} batches")
        except Exception as e:
            logger.error(f"Failed to enqueue bulk emails: {e}")

    def get_email(self, email_id: int) -> Optional[Email]:
        """Get email by ID with tracking events."""
        return self.db.query(Email).filter(Email.id == email_id).first()

    def list_emails(
        self,
        status: Optional[EmailStatus] = None,
        recipient: Optional[str] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        skip: int = 0,
        limit: int = 100,
    ) -> tuple[list[Email], int]:
        """List emails with filtering."""
        query = self.db.query(Email)

        if status:
            query = query.filter(Email.status == status)
        if recipient:
            query = query.filter(Email.recipient_email.ilike(f"%{recipient}%"))
        if start_date:
            query = query.filter(Email.created_at >= start_date)
        if end_date:
            query = query.filter(Email.created_at <= end_date)

        total = query.count()
        emails = query.order_by(Email.created_at.desc()).offset(skip).limit(limit).all()

        return emails, total

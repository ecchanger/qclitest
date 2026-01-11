from pydantic import BaseModel, EmailStr
from typing import Optional
from datetime import datetime
from app.models.email import EmailStatus


class EmailCreate(BaseModel):
    recipient_email: EmailStr
    recipient_name: Optional[str] = None
    subject: Optional[str] = None
    html_body: Optional[str] = None
    text_body: Optional[str] = None
    template_id: Optional[int] = None
    template_variables: Optional[dict] = None
    is_marketing: bool = False


class EmailResponse(BaseModel):
    id: int
    recipient_email: str
    recipient_name: Optional[str]
    subject: str
    status: EmailStatus
    provider_used: Optional[str]
    provider_message_id: Optional[str]
    error_message: Optional[str]
    is_marketing: bool
    sent_at: Optional[datetime]
    created_at: datetime

    class Config:
        from_attributes = True


class EmailListResponse(BaseModel):
    emails: list[EmailResponse]
    total: int
    limit: int
    offset: int


class BulkRecipient(BaseModel):
    email: EmailStr
    name: Optional[str] = None
    variables: Optional[dict] = None


class BulkEmailRequest(BaseModel):
    recipients: list[BulkRecipient]
    subject: Optional[str] = None
    html_body: Optional[str] = None
    template_id: Optional[int] = None
    is_marketing: bool = False


class BulkEmailResponse(BaseModel):
    job_id: str
    total_recipients: int
    queued_count: int
    skipped_unsubscribed: int

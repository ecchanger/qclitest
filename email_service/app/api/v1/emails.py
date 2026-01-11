from typing import Optional
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.email import EmailStatus
from app.schemas.email import (
    EmailCreate,
    EmailResponse,
    EmailListResponse,
    BulkEmailRequest,
    BulkEmailResponse,
)
from app.services.email_service import EmailService
from app.services.tracking_service import TrackingService
from app.schemas.tracking import TrackingEventResponse

router = APIRouter()


@router.post("/send", response_model=EmailResponse)
def send_email(
    email_data: EmailCreate,
    queue: bool = Query(True, description="Queue email for background processing"),
    db: Session = Depends(get_db),
):
    """Send a single email."""
    service = EmailService(db)
    try:
        email = service.send_email(email_data, queue=queue)
        return email
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/send-bulk", response_model=BulkEmailResponse)
def send_bulk_emails(
    bulk_request: BulkEmailRequest,
    db: Session = Depends(get_db),
):
    """Send bulk emails (queued for background processing)."""
    service = EmailService(db)
    try:
        job_id, total, queued, skipped = service.send_bulk_emails(bulk_request)
        return BulkEmailResponse(
            job_id=job_id,
            total_recipients=total,
            queued_count=queued,
            skipped_unsubscribed=skipped,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/{email_id}", response_model=EmailResponse)
def get_email(
    email_id: int,
    db: Session = Depends(get_db),
):
    """Get email by ID."""
    service = EmailService(db)
    email = service.get_email(email_id)
    if not email:
        raise HTTPException(status_code=404, detail="Email not found")
    return email


@router.get("/{email_id}/events", response_model=list[TrackingEventResponse])
def get_email_events(
    email_id: int,
    db: Session = Depends(get_db),
):
    """Get tracking events for an email."""
    service = EmailService(db)
    email = service.get_email(email_id)
    if not email:
        raise HTTPException(status_code=404, detail="Email not found")
    
    tracking_service = TrackingService(db)
    events = tracking_service.get_events_for_email(email_id)
    return events


@router.get("", response_model=EmailListResponse)
def list_emails(
    status: Optional[EmailStatus] = None,
    recipient: Optional[str] = None,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: Session = Depends(get_db),
):
    """List emails with optional filtering."""
    service = EmailService(db)
    emails, total = service.list_emails(
        status=status,
        recipient=recipient,
        start_date=start_date,
        end_date=end_date,
        skip=skip,
        limit=limit,
    )
    return EmailListResponse(
        emails=emails,
        total=total,
        limit=limit,
        offset=skip,
    )

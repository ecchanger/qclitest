import logging
from fastapi import APIRouter, Depends, Request, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.email import Email
from app.models.tracking import EventType
from app.services.tracking_service import TrackingService
from app.providers.factory import get_provider_factory

router = APIRouter()
logger = logging.getLogger(__name__)


@router.post("/sendgrid")
async def sendgrid_webhook(
    request: Request,
    db: Session = Depends(get_db),
):
    """Handle SendGrid webhook events."""
    try:
        events = await request.json()
        
        if not isinstance(events, list):
            events = [events]
        
        provider = get_provider_factory().get_provider_by_name("sendgrid")
        tracking_service = TrackingService(db)
        
        processed = 0
        for event_payload in events:
            try:
                event_type, message_id, event_data = provider.parse_webhook_event(event_payload)
                
                if not message_id:
                    continue
                
                email = db.query(Email).filter(
                    Email.provider_message_id == message_id
                ).first()
                
                if not email:
                    logger.warning(f"Email not found for message_id: {message_id}")
                    continue
                
                try:
                    normalized_event = EventType(event_type)
                except ValueError:
                    logger.warning(f"Unknown event type: {event_type}")
                    continue
                
                tracking_service.record_event(
                    email_id=email.id,
                    event_type=normalized_event,
                    event_data=event_data,
                )
                processed += 1
                
            except Exception as e:
                logger.error(f"Error processing SendGrid event: {e}")
                continue
        
        return {"processed": processed}
        
    except Exception as e:
        logger.error(f"SendGrid webhook error: {e}")
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/mailgun")
async def mailgun_webhook(
    request: Request,
    db: Session = Depends(get_db),
):
    """Handle Mailgun webhook events."""
    try:
        content_type = request.headers.get("content-type", "")
        
        if "application/json" in content_type:
            payload = await request.json()
        else:
            form_data = await request.form()
            payload = dict(form_data)
        
        provider = get_provider_factory().get_provider_by_name("mailgun")
        tracking_service = TrackingService(db)
        
        event_type, message_id, event_data = provider.parse_webhook_event(payload)
        
        if not message_id:
            return {"status": "skipped", "reason": "no message_id"}
        
        email = db.query(Email).filter(
            Email.provider_message_id == message_id
        ).first()
        
        if not email:
            logger.warning(f"Email not found for message_id: {message_id}")
            return {"status": "skipped", "reason": "email not found"}
        
        try:
            normalized_event = EventType(event_type)
        except ValueError:
            logger.warning(f"Unknown event type: {event_type}")
            return {"status": "skipped", "reason": f"unknown event type: {event_type}"}
        
        tracking_service.record_event(
            email_id=email.id,
            event_type=normalized_event,
            event_data=event_data,
        )
        
        return {"status": "processed"}
        
    except Exception as e:
        logger.error(f"Mailgun webhook error: {e}")
        raise HTTPException(status_code=400, detail=str(e))

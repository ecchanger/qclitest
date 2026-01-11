import logging
import time
from typing import List

from app.database import SessionLocal
from app.services.email_service import EmailService
from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


def send_single_email(email_id: int) -> bool:
    """
    RQ job function to send a single email.
    """
    logger.info(f"Worker: Processing email {email_id}")
    
    db = SessionLocal()
    try:
        service = EmailService(db)
        success = service.send_email_immediate(email_id)
        
        if success:
            logger.info(f"Worker: Successfully sent email {email_id}")
        else:
            logger.error(f"Worker: Failed to send email {email_id}")
        
        return success
    except Exception as e:
        logger.error(f"Worker: Exception processing email {email_id}: {e}")
        raise
    finally:
        db.close()


def send_bulk_email_batch(email_ids: List[int]) -> dict:
    """
    RQ job function to send a batch of emails.
    """
    logger.info(f"Worker: Processing batch of {len(email_ids)} emails")
    
    results = {
        "success": 0,
        "failed": 0,
        "total": len(email_ids),
    }
    
    db = SessionLocal()
    try:
        service = EmailService(db)
        
        for email_id in email_ids:
            try:
                success = service.send_email_immediate(email_id)
                if success:
                    results["success"] += 1
                else:
                    results["failed"] += 1
                
                time.sleep(0.1)
                
            except Exception as e:
                logger.error(f"Worker: Failed to send email {email_id}: {e}")
                results["failed"] += 1
        
        logger.info(f"Worker: Batch complete - {results['success']} sent, {results['failed']} failed")
        return results
        
    finally:
        db.close()

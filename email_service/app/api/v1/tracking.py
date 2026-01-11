from fastapi import APIRouter, Depends, Request
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.database import get_db
from app.services.tracking_service import TrackingService

router = APIRouter()


@router.get("/open/{token}")
def track_open(
    token: str,
    request: Request,
    db: Session = Depends(get_db),
):
    """Tracking pixel endpoint - returns 1x1 transparent GIF."""
    service = TrackingService(db)
    
    email_id = service.decode_tracking_token(token)
    
    if email_id:
        ip_address = request.headers.get("X-Forwarded-For", request.client.host if request.client else None)
        user_agent = request.headers.get("User-Agent")
        
        service.record_open(
            email_id=email_id,
            ip_address=ip_address,
            user_agent=user_agent,
        )
    
    pixel_bytes = TrackingService.get_tracking_pixel_bytes()
    
    return Response(
        content=pixel_bytes,
        media_type="image/gif",
        headers={
            "Cache-Control": "no-store, no-cache, must-revalidate, max-age=0",
            "Pragma": "no-cache",
            "Expires": "0",
        }
    )

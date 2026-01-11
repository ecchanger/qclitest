from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, EmailStr
from sqlalchemy.orm import Session

from app.database import get_db
from app.services.unsubscribe_service import UnsubscribeService

router = APIRouter()


class UnsubscribeRequest(BaseModel):
    email: EmailStr
    reason: Optional[str] = None


class UnsubscribeResponse(BaseModel):
    message: str
    email: str


@router.get("/{token}", response_class=HTMLResponse)
def unsubscribe_page(
    token: str,
    db: Session = Depends(get_db),
):
    """Display unsubscribe confirmation page."""
    service = UnsubscribeService(db)
    email = service.decode_unsubscribe_token(token)
    
    if not email:
        return HTMLResponse(
            content="""
            <!DOCTYPE html>
            <html>
            <head><title>Invalid Link</title></head>
            <body style="font-family: Arial, sans-serif; max-width: 600px; margin: 50px auto; padding: 20px;">
                <h1>Invalid Unsubscribe Link</h1>
                <p>This unsubscribe link is invalid or has expired.</p>
            </body>
            </html>
            """,
            status_code=400,
        )
    
    already_unsubscribed = service.is_unsubscribed(email)
    
    if already_unsubscribed:
        return HTMLResponse(
            content=f"""
            <!DOCTYPE html>
            <html>
            <head><title>Already Unsubscribed</title></head>
            <body style="font-family: Arial, sans-serif; max-width: 600px; margin: 50px auto; padding: 20px;">
                <h1>Already Unsubscribed</h1>
                <p>The email address <strong>{email}</strong> has already been unsubscribed from our mailing list.</p>
            </body>
            </html>
            """,
        )
    
    return HTMLResponse(
        content=f"""
        <!DOCTYPE html>
        <html>
        <head><title>Unsubscribe</title></head>
        <body style="font-family: Arial, sans-serif; max-width: 600px; margin: 50px auto; padding: 20px;">
            <h1>Unsubscribe from Mailing List</h1>
            <p>You are about to unsubscribe <strong>{email}</strong> from our mailing list.</p>
            <form action="/api/v1/unsubscribe" method="POST" style="margin-top: 20px;">
                <input type="hidden" name="email" value="{email}">
                <div style="margin-bottom: 15px;">
                    <label for="reason">Reason for unsubscribing (optional):</label><br>
                    <textarea name="reason" id="reason" rows="3" style="width: 100%; margin-top: 5px;"></textarea>
                </div>
                <button type="submit" style="background: #dc3545; color: white; border: none; padding: 10px 20px; cursor: pointer; font-size: 16px;">
                    Unsubscribe
                </button>
            </form>
        </body>
        </html>
        """,
    )


@router.post("", response_model=UnsubscribeResponse)
async def process_unsubscribe(
    request: Request,
    db: Session = Depends(get_db),
):
    """Process unsubscribe request."""
    content_type = request.headers.get("content-type", "")
    
    if "application/json" in content_type:
        data = await request.json()
        email = data.get("email")
        reason = data.get("reason")
    else:
        form_data = await request.form()
        email = form_data.get("email")
        reason = form_data.get("reason")
    
    if not email:
        raise HTTPException(status_code=400, detail="Email is required")
    
    service = UnsubscribeService(db)
    
    ip_address = request.headers.get("X-Forwarded-For", request.client.host if request.client else None)
    
    service.unsubscribe(
        email=str(email),
        reason=str(reason) if reason else None,
        ip_address=ip_address,
    )
    
    return UnsubscribeResponse(
        message="Successfully unsubscribed",
        email=str(email),
    )


@router.get("/check/{email}")
def check_unsubscribed(
    email: str,
    db: Session = Depends(get_db),
):
    """Check if an email is unsubscribed."""
    service = UnsubscribeService(db)
    is_unsubscribed = service.is_unsubscribed(email)
    return {"email": email, "unsubscribed": is_unsubscribed}

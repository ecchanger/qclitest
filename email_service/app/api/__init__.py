from fastapi import APIRouter
from app.api.v1 import emails, templates, webhooks, tracking, unsubscribe, dashboard

api_router = APIRouter()

api_router.include_router(emails.router, prefix="/emails", tags=["emails"])
api_router.include_router(templates.router, prefix="/templates", tags=["templates"])
api_router.include_router(webhooks.router, prefix="/webhooks", tags=["webhooks"])
api_router.include_router(tracking.router, prefix="/track", tags=["tracking"])
api_router.include_router(unsubscribe.router, prefix="/unsubscribe", tags=["unsubscribe"])
api_router.include_router(dashboard.router, prefix="/dashboard", tags=["dashboard"])

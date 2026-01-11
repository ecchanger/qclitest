from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.template import (
    TemplateCreate,
    TemplateUpdate,
    TemplateResponse,
    TemplatePreviewRequest,
    TemplatePreviewResponse,
)
from app.services.template_service import TemplateService

router = APIRouter()


@router.post("", response_model=TemplateResponse)
def create_template(
    template_data: TemplateCreate,
    db: Session = Depends(get_db),
):
    """Create a new email template."""
    service = TemplateService(db)
    
    existing = service.get_template_by_name(template_data.name)
    if existing:
        raise HTTPException(status_code=400, detail="Template with this name already exists")
    
    template = service.create_template(template_data)
    return template


@router.get("", response_model=list[TemplateResponse])
def list_templates(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: Session = Depends(get_db),
):
    """List all active templates."""
    service = TemplateService(db)
    templates = service.list_templates(skip=skip, limit=limit)
    return templates


@router.get("/{template_id}", response_model=TemplateResponse)
def get_template(
    template_id: int,
    db: Session = Depends(get_db),
):
    """Get a template by ID."""
    service = TemplateService(db)
    template = service.get_template(template_id)
    if not template:
        raise HTTPException(status_code=404, detail="Template not found")
    return template


@router.put("/{template_id}", response_model=TemplateResponse)
def update_template(
    template_id: int,
    template_data: TemplateUpdate,
    db: Session = Depends(get_db),
):
    """Update a template."""
    service = TemplateService(db)
    template = service.update_template(template_id, template_data)
    if not template:
        raise HTTPException(status_code=404, detail="Template not found")
    return template


@router.delete("/{template_id}")
def delete_template(
    template_id: int,
    db: Session = Depends(get_db),
):
    """Deactivate a template (soft delete)."""
    service = TemplateService(db)
    success = service.delete_template(template_id)
    if not success:
        raise HTTPException(status_code=404, detail="Template not found")
    return {"message": "Template deactivated"}


@router.post("/{template_id}/preview", response_model=TemplatePreviewResponse)
def preview_template(
    template_id: int,
    preview_data: TemplatePreviewRequest,
    db: Session = Depends(get_db),
):
    """Preview a template with test variables."""
    service = TemplateService(db)
    subject, html_body, text_body = service.render(template_id, preview_data.variables)
    
    if subject is None:
        raise HTTPException(status_code=404, detail="Template not found")
    
    return TemplatePreviewResponse(
        subject=subject,
        html_body=html_body,
        text_body=text_body,
    )

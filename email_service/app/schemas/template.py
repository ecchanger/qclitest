from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class TemplateCreate(BaseModel):
    name: str
    subject: str
    html_body: str
    text_body: Optional[str] = None
    description: Optional[str] = None


class TemplateUpdate(BaseModel):
    name: Optional[str] = None
    subject: Optional[str] = None
    html_body: Optional[str] = None
    text_body: Optional[str] = None
    description: Optional[str] = None


class TemplateResponse(BaseModel):
    id: int
    name: str
    subject: str
    html_body: str
    text_body: Optional[str]
    description: Optional[str]
    is_active: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class TemplatePreviewRequest(BaseModel):
    variables: dict


class TemplatePreviewResponse(BaseModel):
    subject: str
    html_body: str
    text_body: Optional[str]

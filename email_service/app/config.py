from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    # Database
    database_url: str = "sqlite:///./email_service.db"
    
    # Redis
    redis_url: str = "redis://localhost:6379/0"
    
    # SendGrid
    sendgrid_api_key: str = ""
    sendgrid_from_email: str = "noreply@example.com"
    sendgrid_from_name: str = "Email Service"
    
    # Mailgun
    mailgun_api_key: str = ""
    mailgun_domain: str = ""
    mailgun_from_email: str = "noreply@example.com"
    
    # Email settings
    email_primary_provider: str = "sendgrid"
    email_tracking_domain: str = "http://localhost:8000"
    
    # Security
    secret_key: str = "change-me-in-production"
    
    # Queue settings
    bulk_batch_size: int = 100
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


@lru_cache
def get_settings() -> Settings:
    return Settings()

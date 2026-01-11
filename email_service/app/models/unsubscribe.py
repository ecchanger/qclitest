from sqlalchemy import Column, Integer, String, DateTime, Text
from datetime import datetime

from app.database import Base


class Unsubscribe(Base):
    __tablename__ = "unsubscribes"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    reason = Column(Text, nullable=True)
    
    ip_address = Column(String(45), nullable=True)
    
    unsubscribed_at = Column(DateTime, default=datetime.utcnow)

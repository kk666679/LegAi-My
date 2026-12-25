from __future__ import annotations

from datetime import datetime

from sqlalchemy import Column, DateTime, Integer, String, Text

from app.core.db import Base


class Act(Base):
    __tablename__ = "acts"

    id = Column(Integer, primary_key=True, index=True)
    act_number = Column(Integer, unique=True, index=True, nullable=False)
    title = Column(String, nullable=False)
    source_url = Column(String, nullable=False)
    pdf_url = Column(String, nullable=True)
    full_text = Column(Text, nullable=False)
    fetched_at = Column(DateTime, default=datetime.utcnow, nullable=False)

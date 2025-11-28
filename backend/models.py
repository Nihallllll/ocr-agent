"""SQLAlchemy database models."""
from sqlalchemy import Column, Integer, String, Text, DateTime, Boolean, JSON
from sqlalchemy.sql import func
from .database import Base


class Document(Base):
    """Document model representing a user's document session."""
    __tablename__ = "documents"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), default="Untitled Document")
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    is_exported = Column(Boolean, default=False)


class Page(Base):
    """Page model representing a single page in a document."""
    __tablename__ = "pages"
    
    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(Integer, index=True)
    page_order = Column(Integer, default=0)
    content = Column(Text, default="")  # HTML content from TipTap
    content_json = Column(JSON, nullable=True)  # TipTap JSON format
    plain_text = Column(Text, default="")  # Plain text version for export
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())


class ExtractionHistory(Base):
    """History of OCR extractions for reference."""
    __tablename__ = "extraction_history"
    
    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(Integer, index=True, nullable=True)
    extraction_type = Column(String(50))  # "text", "formula"
    model_used = Column(String(50))  # "paddleocr", "easyocr", "pix2tex"
    result_text = Column(Text)
    result_latex = Column(Text, nullable=True)
    result_mathml = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

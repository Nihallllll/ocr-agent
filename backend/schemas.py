"""Pydantic schemas for request/response validation."""
from pydantic import BaseModel
from datetime import datetime
from typing import Optional, Any


# === OCR Schemas ===

class OCRRequest(BaseModel):
    """Request for OCR extraction."""
    image_data: str  # Base64 encoded image
    model: str = "paddleocr"  # "paddleocr", "easyocr", "pix2tex"
    extraction_type: str = "text"  # "text" or "formula"


class OCRResponse(BaseModel):
    """Response from OCR extraction."""
    success: bool
    text: Optional[str] = None
    latex: Optional[str] = None
    mathml: Optional[str] = None
    model_used: str
    extraction_type: str
    error: Optional[str] = None


# === Document Schemas ===

class DocumentCreate(BaseModel):
    """Schema for creating a new document."""
    name: str = "Untitled Document"


class DocumentResponse(BaseModel):
    """Schema for document response."""
    id: int
    name: str
    created_at: datetime
    updated_at: Optional[datetime] = None
    is_exported: bool
    
    class Config:
        from_attributes = True


# === Page Schemas ===

class PageCreate(BaseModel):
    """Schema for creating a new page."""
    document_id: int
    content: str = ""
    content_json: Optional[dict] = None
    plain_text: str = ""
    page_order: Optional[int] = None


class PageUpdate(BaseModel):
    """Schema for updating a page."""
    content: Optional[str] = None
    content_json: Optional[dict] = None
    plain_text: Optional[str] = None
    page_order: Optional[int] = None


class PageResponse(BaseModel):
    """Schema for page response."""
    id: int
    document_id: int
    page_order: int
    content: str
    content_json: Optional[dict] = None
    plain_text: str
    created_at: datetime
    updated_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True


class PageReorder(BaseModel):
    """Schema for reordering pages."""
    page_ids: list[int]  # List of page IDs in new order


# === Export Schemas ===

class ExportRequest(BaseModel):
    """Request for exporting document."""
    document_id: int
    format: str = "pdf"  # "pdf" or "text"
    delete_after: bool = False


class ExportResponse(BaseModel):
    """Response from export."""
    success: bool
    file_path: Optional[str] = None
    error: Optional[str] = None

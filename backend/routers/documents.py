"""Document Router - Handles document CRUD endpoints."""
from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session
from typing import List
from ..database import get_db
from ..schemas import (
    DocumentCreate, DocumentResponse,
    PageCreate, PageUpdate, PageResponse, PageReorder
)
from ..services.document_service import DocumentService, PageService

router = APIRouter(prefix="/documents", tags=["Documents"])


# === Document Endpoints ===

@router.post("/", response_model=DocumentResponse)
async def create_document(data: DocumentCreate, db: Session = Depends(get_db)):
    """Create a new document."""
    doc = DocumentService.create_document(db, data)
    return doc


@router.get("/", response_model=List[DocumentResponse])
async def get_all_documents(db: Session = Depends(get_db)):
    """Get all documents."""
    return DocumentService.get_all_documents(db)


@router.get("/{document_id}", response_model=DocumentResponse)
async def get_document(document_id: int, db: Session = Depends(get_db)):
    """Get a document by ID."""
    doc = DocumentService.get_document(db, document_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    return doc


@router.put("/{document_id}", response_model=DocumentResponse)
async def update_document(document_id: int, name: str, db: Session = Depends(get_db)):
    """Update a document's name."""
    doc = DocumentService.update_document(db, document_id, name)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    return doc


@router.delete("/{document_id}")
async def delete_document(document_id: int, db: Session = Depends(get_db)):
    """Delete a document and all its pages."""
    success = DocumentService.delete_document(db, document_id)
    if not success:
        raise HTTPException(status_code=404, detail="Document not found")
    return {"success": True, "message": "Document deleted"}


# === Page Endpoints ===

@router.post("/{document_id}/pages", response_model=PageResponse)
async def create_page(document_id: int, data: PageCreate, db: Session = Depends(get_db)):
    """Create a new page in a document."""
    # Verify document exists
    doc = DocumentService.get_document(db, document_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    
    data.document_id = document_id
    page = PageService.create_page(db, data)
    return page


@router.get("/{document_id}/pages", response_model=List[PageResponse])
async def get_document_pages(document_id: int, db: Session = Depends(get_db)):
    """Get all pages for a document, ordered."""
    return PageService.get_pages_by_document(db, document_id)


@router.get("/{document_id}/pages/{page_id}", response_model=PageResponse)
async def get_page(document_id: int, page_id: int, db: Session = Depends(get_db)):
    """Get a specific page."""
    page = PageService.get_page(db, page_id)
    if not page or page.document_id != document_id:
        raise HTTPException(status_code=404, detail="Page not found")
    return page


@router.put("/{document_id}/pages/{page_id}", response_model=PageResponse)
async def update_page(
    document_id: int,
    page_id: int,
    data: PageUpdate,
    db: Session = Depends(get_db)
):
    """Update a page's content."""
    page = PageService.get_page(db, page_id)
    if not page or page.document_id != document_id:
        raise HTTPException(status_code=404, detail="Page not found")
    
    updated_page = PageService.update_page(db, page_id, data)
    return updated_page


@router.delete("/{document_id}/pages/{page_id}")
async def delete_page(document_id: int, page_id: int, db: Session = Depends(get_db)):
    """Delete a page."""
    page = PageService.get_page(db, page_id)
    if not page or page.document_id != document_id:
        raise HTTPException(status_code=404, detail="Page not found")
    
    success = PageService.delete_page(db, page_id)
    return {"success": success, "message": "Page deleted"}


@router.post("/{document_id}/pages/reorder", response_model=List[PageResponse])
async def reorder_pages(
    document_id: int,
    data: PageReorder,
    db: Session = Depends(get_db)
):
    """Reorder pages in a document."""
    pages = PageService.reorder_pages(db, document_id, data.page_ids)
    return pages

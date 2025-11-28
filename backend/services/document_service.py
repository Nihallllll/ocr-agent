"""Document and Page Service - Handles CRUD operations."""
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import List, Optional
from ..models import Document, Page, ExtractionHistory
from ..schemas import (
    DocumentCreate, PageCreate, PageUpdate
)


class DocumentService:
    """Service for document operations."""
    
    @staticmethod
    def create_document(db: Session, data: DocumentCreate) -> Document:
        """Create a new document."""
        doc = Document(name=data.name)
        db.add(doc)
        db.commit()
        db.refresh(doc)
        return doc
    
    @staticmethod
    def get_document(db: Session, document_id: int) -> Optional[Document]:
        """Get a document by ID."""
        return db.query(Document).filter(Document.id == document_id).first()
    
    @staticmethod
    def get_all_documents(db: Session) -> List[Document]:
        """Get all documents."""
        return db.query(Document).order_by(Document.created_at.desc()).all()
    
    @staticmethod
    def update_document(db: Session, document_id: int, name: str) -> Optional[Document]:
        """Update a document's name."""
        doc = db.query(Document).filter(Document.id == document_id).first()
        if doc:
            doc.name = name
            db.commit()
            db.refresh(doc)
        return doc
    
    @staticmethod
    def delete_document(db: Session, document_id: int) -> bool:
        """Delete a document and its pages."""
        # Delete all pages first
        db.query(Page).filter(Page.document_id == document_id).delete()
        # Delete document
        result = db.query(Document).filter(Document.id == document_id).delete()
        db.commit()
        return result > 0
    
    @staticmethod
    def mark_exported(db: Session, document_id: int) -> Optional[Document]:
        """Mark a document as exported."""
        doc = db.query(Document).filter(Document.id == document_id).first()
        if doc:
            doc.is_exported = True
            db.commit()
            db.refresh(doc)
        return doc


class PageService:
    """Service for page operations."""
    
    @staticmethod
    def create_page(db: Session, data: PageCreate) -> Page:
        """Create a new page."""
        # Get the next order number if not provided
        if data.page_order is None:
            max_order = db.query(func.max(Page.page_order)).filter(
                Page.document_id == data.document_id
            ).scalar()
            data.page_order = (max_order or 0) + 1
        
        page = Page(
            document_id=data.document_id,
            content=data.content,
            content_json=data.content_json,
            plain_text=data.plain_text,
            page_order=data.page_order
        )
        db.add(page)
        db.commit()
        db.refresh(page)
        return page
    
    @staticmethod
    def get_page(db: Session, page_id: int) -> Optional[Page]:
        """Get a page by ID."""
        return db.query(Page).filter(Page.id == page_id).first()
    
    @staticmethod
    def get_pages_by_document(db: Session, document_id: int) -> List[Page]:
        """Get all pages for a document, ordered."""
        return db.query(Page).filter(
            Page.document_id == document_id
        ).order_by(Page.page_order).all()
    
    @staticmethod
    def update_page(db: Session, page_id: int, data: PageUpdate) -> Optional[Page]:
        """Update a page."""
        page = db.query(Page).filter(Page.id == page_id).first()
        if page:
            if data.content is not None:
                page.content = data.content
            if data.content_json is not None:
                page.content_json = data.content_json
            if data.plain_text is not None:
                page.plain_text = data.plain_text
            if data.page_order is not None:
                page.page_order = data.page_order
            db.commit()
            db.refresh(page)
        return page
    
    @staticmethod
    def delete_page(db: Session, page_id: int) -> bool:
        """Delete a page."""
        result = db.query(Page).filter(Page.id == page_id).delete()
        db.commit()
        return result > 0
    
    @staticmethod
    def reorder_pages(db: Session, document_id: int, page_ids: List[int]) -> List[Page]:
        """Reorder pages based on provided order."""
        pages = []
        for order, page_id in enumerate(page_ids):
            page = db.query(Page).filter(
                Page.id == page_id,
                Page.document_id == document_id
            ).first()
            if page:
                page.page_order = order
                pages.append(page)
        db.commit()
        return pages
    
    @staticmethod
    def delete_pages_by_document(db: Session, document_id: int) -> int:
        """Delete all pages for a document."""
        result = db.query(Page).filter(Page.document_id == document_id).delete()
        db.commit()
        return result


class ExtractionService:
    """Service for extraction history."""
    
    @staticmethod
    def save_extraction(
        db: Session,
        document_id: Optional[int],
        extraction_type: str,
        model_used: str,
        result_text: str,
        result_latex: Optional[str] = None,
        result_mathml: Optional[str] = None
    ) -> ExtractionHistory:
        """Save an extraction to history."""
        extraction = ExtractionHistory(
            document_id=document_id,
            extraction_type=extraction_type,
            model_used=model_used,
            result_text=result_text,
            result_latex=result_latex,
            result_mathml=result_mathml
        )
        db.add(extraction)
        db.commit()
        db.refresh(extraction)
        return extraction

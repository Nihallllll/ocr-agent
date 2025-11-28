"""Export Router - Handles document export endpoints."""
from fastapi import APIRouter, HTTPException, Depends
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from ..database import get_db
from ..schemas import ExportRequest, ExportResponse
from ..services.document_service import DocumentService, PageService
from ..services.export_service import export_service
import os

router = APIRouter(prefix="/export", tags=["Export"])


@router.post("/", response_model=ExportResponse)
async def export_document(request: ExportRequest, db: Session = Depends(get_db)):
    """
    Export a document to PDF or text format.
    
    - **document_id**: ID of the document to export
    - **format**: Export format ("pdf" or "text")
    - **delete_after**: Whether to delete the document after export
    """
    # Get document
    doc = DocumentService.get_document(db, request.document_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    
    # Get all pages in order
    pages = PageService.get_pages_by_document(db, request.document_id)
    if not pages:
        raise HTTPException(status_code=400, detail="Document has no pages")
    
    # Extract content from pages
    pages_content = [page.content for page in pages]
    
    # Export based on format
    if request.format == "pdf":
        filepath, error = export_service.export_to_pdf(pages_content, doc.name)
    elif request.format == "text":
        filepath, error = export_service.export_to_text(pages_content, doc.name)
    else:
        raise HTTPException(status_code=400, detail=f"Invalid format: {request.format}")
    
    if error:
        return ExportResponse(success=False, error=error)
    
    # Mark document as exported
    DocumentService.mark_exported(db, request.document_id)
    
    # Optionally delete after export
    if request.delete_after:
        DocumentService.delete_document(db, request.document_id)
    
    return ExportResponse(success=True, file_path=filepath)


@router.get("/download/{filename}")
async def download_export(filename: str):
    """Download an exported file."""
    filepath = os.path.join(export_service.EXPORT_DIR, filename)
    
    if not os.path.exists(filepath):
        raise HTTPException(status_code=404, detail="File not found")
    
    # Determine media type
    if filename.endswith('.pdf'):
        media_type = "application/pdf"
    else:
        media_type = "text/plain"
    
    return FileResponse(
        filepath,
        media_type=media_type,
        filename=filename
    )


@router.delete("/file/{filename}")
async def delete_export_file(filename: str):
    """Delete an exported file."""
    filepath = os.path.join(export_service.EXPORT_DIR, filename)
    success = export_service.delete_export_file(filepath)
    
    if not success:
        raise HTTPException(status_code=404, detail="File not found")
    
    return {"success": True, "message": "File deleted"}

"""Word Document Router - API endpoints for Word document operations."""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from typing import Optional, List
import logging
import os
from pathlib import Path

from ..services.word_mcp_service import (
    create_word_document_direct,
    render_latex_to_image
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/word", tags=["Word Document"])


class ContentBlock(BaseModel):
    """A block of content to add to the document."""
    type: str = Field(description="Type: 'heading', 'paragraph', 'formula'")
    content: str = Field(description="The text content or LaTeX formula")
    level: Optional[int] = Field(default=1, description="Heading level (1-6)")


class CreateDocumentRequest(BaseModel):
    """Request to create a Word document with content."""
    file_path: str = Field(description="Full path where to save the document")
    file_name: str = Field(description="Name of the document file")
    content_blocks: List[ContentBlock] = Field(description="List of content blocks")
    title: Optional[str] = Field(default=None, description="Document title")


class CreateDocumentResponse(BaseModel):
    """Response from document creation."""
    success: bool
    message: str
    file_path: Optional[str] = None


class QuickExportRequest(BaseModel):
    """Quick export request with just content and path."""
    file_path: str = Field(description="Directory path where to save")
    file_name: str = Field(description="File name (without extension)")
    content: str = Field(description="Text content to export")
    content_type: str = Field(default="text", description="Type: 'text' or 'formula'")


@router.post("/create", response_model=CreateDocumentResponse)
async def create_document(request: CreateDocumentRequest):
    """
    Create a Word document with the provided content blocks.
    
    Content blocks can be:
    - heading: A heading with specified level
    - paragraph: Regular paragraph text
    - formula: LaTeX formula (will be rendered as image)
    """
    try:
        # Construct full file path
        full_path = os.path.join(request.file_path, request.file_name)
        
        # Ensure .docx extension
        if not full_path.lower().endswith('.docx'):
            full_path += '.docx'
        
        # Convert pydantic models to dicts
        blocks = [block.model_dump() for block in request.content_blocks]
        
        # Create the document
        success, message = create_word_document_direct(
            file_path=full_path,
            content_blocks=blocks,
            title=request.title
        )
        
        if success:
            logger.info(f"Document created: {full_path}")
            return CreateDocumentResponse(
                success=True,
                message=message,
                file_path=full_path
            )
        else:
            logger.error(f"Document creation failed: {message}")
            return CreateDocumentResponse(
                success=False,
                message=message
            )
            
    except Exception as e:
        logger.exception(f"Error creating document: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/quick-export", response_model=CreateDocumentResponse)
async def quick_export(request: QuickExportRequest):
    """
    Quick export content to a Word document.
    
    This is a simplified endpoint that takes raw content and exports it.
    Formulas will be rendered as images.
    """
    try:
        # Construct full file path
        full_path = os.path.join(request.file_path, request.file_name)
        
        # Ensure .docx extension
        if not full_path.lower().endswith('.docx'):
            full_path += '.docx'
        
        # Create content blocks based on content type
        if request.content_type == 'formula':
            blocks = [
                {'type': 'formula', 'content': request.content}
            ]
        else:
            # Split content into paragraphs
            paragraphs = request.content.split('\n\n')
            blocks = [
                {'type': 'paragraph', 'content': p.strip()}
                for p in paragraphs if p.strip()
            ]
        
        # Create the document
        success, message = create_word_document_direct(
            file_path=full_path,
            content_blocks=blocks,
            title=request.file_name.replace('.docx', '')
        )
        
        if success:
            logger.info(f"Quick export successful: {full_path}")
            return CreateDocumentResponse(
                success=True,
                message=message,
                file_path=full_path
            )
        else:
            logger.error(f"Quick export failed: {message}")
            return CreateDocumentResponse(
                success=False,
                message=message
            )
            
    except Exception as e:
        logger.exception(f"Error in quick export: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/default-path")
async def get_default_path():
    """Get the default Documents folder path for the current user."""
    try:
        # Get user's Documents folder
        documents_path = str(Path.home() / "Documents")
        
        return {
            "path": documents_path,
            "exists": os.path.exists(documents_path)
        }
    except Exception as e:
        logger.error(f"Error getting default path: {e}")
        return {
            "path": str(Path.home()),
            "exists": True
        }


@router.post("/validate-path")
async def validate_path(path: str):
    """Validate if a path exists and is writable."""
    try:
        exists = os.path.exists(path)
        is_dir = os.path.isdir(path) if exists else False
        
        # Check if writable by trying to create a temp file
        writable = False
        if is_dir:
            try:
                test_file = os.path.join(path, '.write_test')
                with open(test_file, 'w') as f:
                    f.write('test')
                os.remove(test_file)
                writable = True
            except:
                writable = False
        
        return {
            "path": path,
            "exists": exists,
            "is_directory": is_dir,
            "writable": writable
        }
    except Exception as e:
        return {
            "path": path,
            "exists": False,
            "is_directory": False,
            "writable": False,
            "error": str(e)
        }

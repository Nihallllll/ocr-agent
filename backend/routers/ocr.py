"""OCR Router - Handles image OCR endpoints."""
from fastapi import APIRouter, HTTPException
import logging
from ..schemas import OCRRequest, OCRResponse
from ..services.ocr_service import extract_text, extract_formula, check_model_availability

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/ocr", tags=["OCR"])


@router.post("/extract", response_model=OCRResponse)
async def extract_content(request: OCRRequest):
    """
    Extract text or formula from image region.
    
    - **image_data**: Base64 encoded image data
    - **model**: OCR model to use ("paddleocr", "easyocr", "pix2tex")
    - **extraction_type**: Type of extraction ("text" or "formula")
    """
    logger.info(f"OCR extraction request: type={request.extraction_type}, model={request.model}")
    
    try:
        if request.extraction_type == "text":
            text, error = extract_text(request.image_data, request.model)
            
            if error:
                logger.error(f"OCR extraction failed: {error}")
                return OCRResponse(
                    success=False,
                    error=error,
                    model_used=request.model,
                    extraction_type=request.extraction_type
                )
            
            logger.info(f"OCR extraction successful: {len(text)} chars")
            return OCRResponse(
                success=True,
                text=text,
                model_used=request.model,
                extraction_type=request.extraction_type
            )
        
        elif request.extraction_type == "formula":
            latex, mathml, error = extract_formula(request.image_data, model=request.model)
            
            if error:
                logger.error(f"Formula extraction failed: {error}")
                return OCRResponse(
                    success=False,
                    error=error,
                    model_used=request.model,
                    extraction_type=request.extraction_type
                )
            
            logger.info(f"Formula extraction successful: {latex[:50] if latex else 'empty'}...")
            return OCRResponse(
                success=True,
                latex=latex,
                mathml=mathml,
                text=latex,  # Also provide latex as text
                model_used=request.model,
                extraction_type=request.extraction_type
            )
        
        else:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid extraction type: {request.extraction_type}"
            )
    
    except Exception as e:
        logger.exception(f"OCR extraction error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/models")
async def get_available_models():
    """Get list of available OCR models with availability status."""
    availability = check_model_availability()
    
    return {
        "text_models": [
            {
                "id": "easyocr", 
                "name": "EasyOCR", 
                "description": "Alternative text recognition (recommended)",
                "available": availability.get("easyocr", False)
            },
            {
                "id": "paddleocr", 
                "name": "PaddleOCR", 
                "description": "Best for general text recognition",
                "available": availability.get("paddleocr", False)
            },
            {
                "id": "pix2text",
                "name": "Pix2Text (Text)",
                "description": "Breezedeus Pix2Text — handles text + mixed content",
                "available": availability.get("pix2text", False)
            },
        ],
        "formula_models": [
            {
                "id": "pix2tex", 
                "name": "pix2tex", 
                "description": "LaTeX formula recognition (lukas-blecher)",
                "available": availability.get("pix2tex", False)
            },
            {
                "id": "pix2text",
                "name": "Pix2Text (Formula)",
                "description": "Breezedeus Pix2Text — high-quality LaTeX formula recognition",
                "available": availability.get("pix2text", False)
            },
        ]
    }


@router.get("/health")
async def health_check():
    """Check OCR service health."""
    return {"status": "healthy", "service": "ocr"}

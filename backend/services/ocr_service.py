"""OCR Service - Handles all OCR model operations."""
import base64
import io
import logging
import traceback
from PIL import Image
from typing import Optional, Tuple
import numpy as np

logger = logging.getLogger(__name__)

# Lazy loading of OCR models to save memory
_paddle_ocr = None
_easy_ocr = None
_pix2tex_model = None
_pix2text_model = None


def get_paddle_ocr():
    """Get or initialize PaddleOCR instance."""
    global _paddle_ocr
    if _paddle_ocr is None:
        logger.info("Initializing PaddleOCR...")
        try:
            from paddleocr import PaddleOCR
            # PaddleOCR 3.x API
            _paddle_ocr = PaddleOCR(
                use_doc_orientation_classify=False,
                use_doc_unwarping=False,
                use_textline_orientation=False,
                lang='en',
            )
            logger.info("PaddleOCR initialized successfully (v3.x API)")
        except TypeError:
            # Fallback to PaddleOCR 2.x API
            from paddleocr import PaddleOCR
            _paddle_ocr = PaddleOCR(
                use_angle_cls=True,
                lang='en',
                use_gpu=False,
                show_log=False
            )
            logger.info("PaddleOCR initialized successfully (v2.x API)")
    return _paddle_ocr


def get_easy_ocr():
    """Get or initialize EasyOCR instance."""
    global _easy_ocr
    if _easy_ocr is None:
        logger.info("Initializing EasyOCR...")
        import easyocr
        _easy_ocr = easyocr.Reader(['en'], gpu=False, verbose=False)
        logger.info("EasyOCR initialized successfully")
    return _easy_ocr


def get_pix2tex():
    """Get or initialize pix2tex instance."""
    global _pix2tex_model
    if _pix2tex_model is None:
        logger.info("Initializing pix2tex...")
        from pix2tex.cli import LatexOCR
        _pix2tex_model = LatexOCR()
        logger.info("pix2tex initialized successfully")
    return _pix2tex_model


def get_pix2text():
    """Get or initialize pix2text instance (breezedeus)."""
    global _pix2text_model
    if _pix2text_model is None:
        logger.info("Initializing pix2text...")
        from pix2text import Pix2Text
        _pix2text_model = Pix2Text.from_config()
        logger.info("pix2text initialized successfully")
    return _pix2text_model


def decode_base64_image(base64_string: str) -> Image.Image:
    """Decode base64 string to PIL Image."""
    # Remove data URL prefix if present
    if ',' in base64_string:
        base64_string = base64_string.split(',')[1]
    
    # Add padding if needed
    padding = 4 - len(base64_string) % 4
    if padding != 4:
        base64_string += '=' * padding
    
    image_data = base64.b64decode(base64_string)
    image = Image.open(io.BytesIO(image_data))
    
    # Convert to RGB if necessary (handle RGBA, P, L modes)
    if image.mode in ('RGBA', 'LA', 'P'):
        # Create a white background for transparent images
        background = Image.new('RGB', image.size, (255, 255, 255))
        if image.mode == 'P':
            image = image.convert('RGBA')
        if image.mode in ('RGBA', 'LA'):
            background.paste(image, mask=image.split()[-1])
            image = background
        else:
            image = image.convert('RGB')
    elif image.mode != 'RGB':
        image = image.convert('RGB')
    
    return image


def run_paddle_ocr(image: Image.Image) -> str:
    """Run PaddleOCR on image and return extracted text."""
    try:
        ocr = get_paddle_ocr()
        # Convert PIL Image to numpy array
        img_array = np.array(image)
        
        # Try PaddleOCR 3.x API first (uses .predict())
        try:
            result = ocr.predict(img_array)
            if result and len(result) > 0:
                # PaddleOCR 3.x returns a list of result objects
                texts = []
                for res in result:
                    if hasattr(res, 'rec_texts'):
                        texts.extend(res.rec_texts)
                    elif isinstance(res, dict) and 'rec_texts' in res:
                        texts.extend(res['rec_texts'])
                if texts:
                    return " ".join(texts)
        except (AttributeError, TypeError):
            pass
        
        # Fallback to PaddleOCR 2.x API (uses .ocr())
        try:
            result = ocr.ocr(img_array, cls=True)
            if not result or not result[0]:
                return ""
            
            # Extract text from results
            texts = []
            for line in result[0]:
                if line and len(line) >= 2:
                    text = line[1][0] if isinstance(line[1], (tuple, list)) else line[1]
                    texts.append(str(text))
            
            return " ".join(texts)
        except Exception as e:
            logger.error(f"PaddleOCR 2.x API error: {e}")
            raise
    
    except Exception as e:
        logger.error(f"PaddleOCR error: {e}\n{traceback.format_exc()}")
        raise


def run_easy_ocr(image: Image.Image) -> str:
    """Run EasyOCR on image and return extracted text."""
    try:
        reader = get_easy_ocr()
        # Convert PIL Image to numpy array
        img_array = np.array(image)
        
        result = reader.readtext(img_array)
        
        if not result:
            return ""
        
        # Extract text from results - each result is (bbox, text, confidence)
        texts = [str(detection[1]) for detection in result if len(detection) >= 2]
        return " ".join(texts)
    
    except Exception as e:
        logger.error(f"EasyOCR error: {e}\n{traceback.format_exc()}")
        raise


def run_pix2tex(image: Image.Image) -> str:
    """Run pix2tex on image and return LaTeX."""
    try:
        model = get_pix2tex()
        
        # pix2tex expects PIL Image directly
        # Resize if image is too large (pix2tex works best with smaller images)
        max_size = 1024
        if image.width > max_size or image.height > max_size:
            ratio = min(max_size / image.width, max_size / image.height)
            new_size = (int(image.width * ratio), int(image.height * ratio))
            image = image.resize(new_size, Image.LANCZOS)
        
        latex = model(image)
        
        # Return the raw LaTeX output - don't modify it
        return str(latex)
    
    except Exception as e:
        logger.error(f"pix2tex error: {e}\n{traceback.format_exc()}")
        raise


def run_pix2text_text(image: Image.Image) -> str:
    """Run pix2text on image and return extracted text."""
    try:
        model = get_pix2text()
        result = model.recognize_text(image, return_text=True)
        return str(result) if result else ""
    except Exception as e:
        logger.error(f"pix2text text error: {e}\n{traceback.format_exc()}")
        raise


def run_pix2text_formula(image: Image.Image) -> str:
    """Run pix2text on image and return LaTeX formula."""
    try:
        model = get_pix2text()
        result = model.recognize_formula(image, return_text=True)
        return str(result) if result else ""
    except Exception as e:
        logger.error(f"pix2text formula error: {e}\n{traceback.format_exc()}")
        raise


def latex_to_mathml(latex: str) -> Optional[str]:
    """Convert LaTeX to MathML."""
    try:
        from latex2mathml import converter
        mathml = converter.convert(latex)
        return mathml
    except ImportError:
        logger.warning("latex2mathml not installed, returning basic wrapper")
        # Return a basic wrapper that MathJax can process
        return f'<math xmlns="http://www.w3.org/1998/Math/MathML"><mtext>{latex}</mtext></math>'
    except Exception as e:
        logger.error(f"LaTeX to MathML conversion error: {e}")
        return None


def extract_text(base64_image: str, model: str = "easyocr") -> Tuple[str, Optional[str]]:
    """
    Extract text from image using specified model.
    
    Returns:
        Tuple of (extracted_text, error_message)
    """
    try:
        logger.info(f"Extracting text with model: {model}")
        image = decode_base64_image(base64_image)
        logger.info(f"Image decoded: {image.size}, mode: {image.mode}")
        
        if model == "paddleocr":
            text = run_paddle_ocr(image)
        elif model == "easyocr":
            text = run_easy_ocr(image)
        elif model == "pix2text":
            text = run_pix2text_text(image)
        else:
            return "", f"Unknown text model: {model}"
        
        logger.info(f"Extracted text ({len(text)} chars): {text[:100] if text else 'empty'}...")
        return text, None
    
    except Exception as e:
        error_msg = f"Text extraction error: {str(e)}"
        logger.error(f"{error_msg}\n{traceback.format_exc()}")
        return "", error_msg


def extract_formula(base64_image: str, model: str = "pix2tex") -> Tuple[str, Optional[str], Optional[str]]:
    """
    Extract formula from image using pix2tex or pix2text.
    
    Args:
        base64_image: Base64 encoded image
        model: Formula OCR model - "pix2tex" or "pix2text"
    
    Returns:
        Tuple of (latex, mathml, error_message)
    """
    try:
        logger.info(f"Extracting formula with {model}")
        image = decode_base64_image(base64_image)
        logger.info(f"Image decoded: {image.size}, mode: {image.mode}")
        
        if model == "pix2text":
            latex = run_pix2text_formula(image)
        else:
            latex = run_pix2tex(image)
        
        logger.info(f"Extracted LaTeX: {latex}")
        
        mathml = latex_to_mathml(latex)
        
        return latex, mathml, None
    
    except Exception as e:
        error_msg = f"Formula extraction error: {str(e)}"
        logger.error(f"{error_msg}\n{traceback.format_exc()}")
        return "", None, error_msg


def preload_models(models: list = None):
    """Preload specified OCR models (call during startup if desired)."""
    if models is None:
        models = ["easyocr"]  # Only preload EasyOCR by default (fastest to load)
    
    logger.info(f"Preloading OCR models: {models}")
    
    for model in models:
        try:
            if model == "paddleocr":
                get_paddle_ocr()
            elif model == "easyocr":
                get_easy_ocr()
            elif model == "pix2tex":
                get_pix2tex()
            elif model == "pix2text":
                get_pix2text()
        except Exception as e:
            logger.warning(f"Failed to preload {model}: {e}")
    
    logger.info("OCR models preloading complete")


def check_model_availability() -> dict:
    """Check which OCR models are available."""
    availability = {
        "paddleocr": False,
        "easyocr": False,
        "pix2tex": False,
        "pix2text": False,
    }
    
    try:
        from paddleocr import PaddleOCR
        availability["paddleocr"] = True
    except ImportError:
        pass
    
    try:
        import easyocr
        availability["easyocr"] = True
    except ImportError:
        pass
    
    try:
        from pix2tex.cli import LatexOCR
        availability["pix2tex"] = True
    except ImportError:
        pass
    
    try:
        from pix2text import Pix2Text
        availability["pix2text"] = True
    except ImportError:
        pass
    
    return availability

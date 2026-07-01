# =============================================================================
# Setu — OCR Fallback Loader (PaddleOCR)
# =============================================================================
# Triggered ONLY when text extraction produces < threshold characters,
# indicating a scanned/image-based resume.
# =============================================================================

import logging
from typing import Tuple

logger = logging.getLogger(__name__)


def load_with_ocr(file_path: str) -> Tuple[str, float]:
    """OCR fallback for scanned/image-based resumes using PaddleOCR.
    
    This loader is ONLY triggered when primary extraction (PDF/DOCX)
    yields text below the configured threshold, suggesting the document
    contains scanned images rather than selectable text.
    
    PaddleOCR is chosen for its strong multilingual support including
    Hindi (Devanagari), Tamil, Telugu, and other Indian scripts.
    
    Args:
        file_path: Path to the PDF/image file
        
    Returns:
        Tuple of (extracted_text, confidence_score)
    """
    try:
        from paddleocr import PaddleOCR
        
        # Initialize with multilingual support
        # lang='en' covers Latin scripts; for Hindi use lang='hi'
        ocr = PaddleOCR(use_angle_cls=True, lang='en', show_log=False)
        
        result = ocr.ocr(file_path, cls=True)
        
        text_parts = []
        total_confidence = 0.0
        num_detections = 0
        
        if result:
            for page_result in result:
                if page_result:
                    for line in page_result:
                        if line and len(line) >= 2:
                            text = line[1][0]  # Detected text
                            conf = line[1][1]  # OCR confidence
                            text_parts.append(text)
                            total_confidence += conf
                            num_detections += 1
        
        full_text = "\n".join(text_parts)
        
        # OCR confidence is the average detection confidence, penalized
        # by 0.1 because OCR text is inherently noisier
        avg_confidence = (total_confidence / num_detections * 0.9) if num_detections > 0 else 0.0
        
        logger.info(f"OCR extracted {len(full_text)} chars from {file_path} "
                     f"({num_detections} detections, confidence: {avg_confidence:.2f})")
        return full_text, avg_confidence
        
    except ImportError:
        logger.warning(
            "PaddleOCR not installed. Install with: "
            "pip install paddlepaddle paddleocr"
        )
        return "", 0.0
    except Exception as e:
        logger.error(f"OCR failed on {file_path}: {e}")
        return "", 0.0

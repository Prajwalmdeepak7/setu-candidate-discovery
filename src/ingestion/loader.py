# =============================================================================
# Setu — Unified Resume Loader Dispatcher
# =============================================================================
# Routes to appropriate loader based on file type, with OCR fallback.
# =============================================================================

import os
import logging
from typing import Tuple

from src.ingestion.pdf_loader import load_pdf
from src.ingestion.docx_loader import load_docx
from src.ingestion.ocr_loader import load_with_ocr

logger = logging.getLogger(__name__)

# Supported file extensions
SUPPORTED_EXTENSIONS = {'.pdf', '.docx', '.doc', '.txt', '.png', '.jpg', '.jpeg', '.tiff'}


def load_resume(file_path: str, ocr_threshold: int = 100) -> Tuple[str, float]:
    """Unified resume loader — dispatches to the right extractor.
    
    Flow:
    1. Detect file type by extension
    2. Extract text using appropriate loader
    3. If extracted text is below ocr_threshold, try OCR fallback
    4. Return best result with confidence score
    
    Args:
        file_path: Absolute or relative path to the resume file
        ocr_threshold: Minimum text length before OCR fallback triggers
        
    Returns:
        Tuple of (extracted_text, parse_confidence)
        
    Raises:
        FileNotFoundError: If the file does not exist
        ValueError: If the file extension is not supported
    """
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"Resume file not found: {file_path}")
    
    ext = os.path.splitext(file_path)[1].lower()
    
    if ext not in SUPPORTED_EXTENSIONS:
        raise ValueError(
            f"Unsupported file type: {ext}. "
            f"Supported: {', '.join(sorted(SUPPORTED_EXTENSIONS))}"
        )
    
    text = ""
    confidence = 0.0
    
    # Route to appropriate loader
    if ext == '.pdf':
        text, confidence = load_pdf(file_path)
    elif ext in ('.docx', '.doc'):
        text, confidence = load_docx(file_path)
    elif ext == '.txt':
        text, confidence = _load_text(file_path)
    elif ext in ('.png', '.jpg', '.jpeg', '.tiff'):
        # Image files go directly to OCR
        text, confidence = load_with_ocr(file_path)
        return text, confidence
    
    # OCR fallback: triggered when extracted text is too short
    if len(text.strip()) < ocr_threshold:
        logger.info(
            f"Extracted text ({len(text.strip())} chars) below threshold "
            f"({ocr_threshold}), triggering OCR fallback for {file_path}"
        )
        ocr_text, ocr_confidence = load_with_ocr(file_path)
        if len(ocr_text.strip()) > len(text.strip()):
            text, confidence = ocr_text, ocr_confidence
    
    return text, confidence


def _load_text(file_path: str) -> Tuple[str, float]:
    """Load plain text resume files.
    
    Args:
        file_path: Path to the text file
        
    Returns:
        Tuple of (text_content, confidence_score)
    """
    try:
        # Try UTF-8 first, then fall back to other encodings
        for encoding in ['utf-8', 'utf-8-sig', 'latin-1', 'cp1252']:
            try:
                with open(file_path, 'r', encoding=encoding) as f:
                    text = f.read()
                
                from src.ingestion.pdf_loader import _compute_text_confidence
                confidence = _compute_text_confidence(text)
                
                logger.info(f"Text file loaded: {len(text)} chars, "
                           f"confidence: {confidence:.2f}")
                return text, confidence
            except UnicodeDecodeError:
                continue
        
        logger.error(f"Could not decode text file: {file_path}")
        return "", 0.0
        
    except Exception as e:
        logger.error(f"Text loader failed on {file_path}: {e}")
        return "", 0.0


def load_resumes_from_directory(
    directory: str, 
    ocr_threshold: int = 100
) -> list:
    """Load all supported resume files from a directory.
    
    Args:
        directory: Path to directory containing resume files
        ocr_threshold: OCR fallback threshold
        
    Returns:
        List of tuples: (file_path, text, confidence)
    """
    results = []
    
    if not os.path.isdir(directory):
        logger.error(f"Directory not found: {directory}")
        return results
    
    for filename in sorted(os.listdir(directory)):
        ext = os.path.splitext(filename)[1].lower()
        if ext in SUPPORTED_EXTENSIONS:
            file_path = os.path.join(directory, filename)
            try:
                text, confidence = load_resume(file_path, ocr_threshold)
                results.append((file_path, text, confidence))
                logger.info(f"Loaded: {filename} ({len(text)} chars, "
                           f"conf: {confidence:.2f})")
            except Exception as e:
                logger.error(f"Failed to load {filename}: {e}")
                results.append((file_path, "", 0.0))
    
    logger.info(f"Loaded {len(results)} resumes from {directory}")
    return results

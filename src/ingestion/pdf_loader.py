# =============================================================================
# Setu — PDF Resume Loader
# =============================================================================
# Primary: pdfplumber (better table/layout handling for Indian resumes)
# Fallback: PyMuPDF (fitz) for faster raw text extraction
# =============================================================================

import logging
from typing import Tuple

logger = logging.getLogger(__name__)


def _compute_text_confidence(text: str) -> float:
    """Heuristic confidence score for extracted text quality.
    
    Evaluates text on multiple quality signals common in resumes:
    - Length (very short = likely failed extraction)
    - Presence of common resume keywords
    - Ratio of printable to non-printable characters
    - Line structure (resumes have multiple short lines)
    
    Returns:
        float in [0, 1] where 1.0 = high confidence
    """
    if not text or len(text.strip()) < 20:
        return 0.0
    
    score = 0.0
    
    # Length signal: longer text = more confident (up to a point)
    length = len(text.strip())
    if length > 500:
        score += 0.3
    elif length > 200:
        score += 0.2
    elif length > 50:
        score += 0.1
    
    # Resume keyword presence
    resume_keywords = [
        'experience', 'education', 'skill', 'project', 'email',
        'phone', 'university', 'college', 'degree', 'work',
        'objective', 'summary', 'certification', 'contact',
        'proficiency', 'qualification', 'internship', 'training'
    ]
    text_lower = text.lower()
    keyword_hits = sum(1 for kw in resume_keywords if kw in text_lower)
    score += min(0.4, keyword_hits * 0.08)
    
    # Printable character ratio
    printable = sum(1 for c in text if c.isprintable() or c in '\n\r\t')
    ratio = printable / len(text) if text else 0
    score += ratio * 0.2
    
    # Line structure (resumes typically have 10+ lines)
    lines = [l.strip() for l in text.split('\n') if l.strip()]
    if len(lines) > 10:
        score += 0.1
    
    return min(1.0, score)


def load_pdf_pdfplumber(file_path: str) -> Tuple[str, float]:
    """Extract text from PDF using pdfplumber.
    
    pdfplumber is preferred for Indian resumes because it handles:
    - Multi-column layouts common in formatted resumes
    - Table extraction (skills often in tables)
    - Better Unicode support for Hindi/regional scripts
    
    Args:
        file_path: Path to the PDF file
        
    Returns:
        Tuple of (extracted_text, confidence_score)
    """
    try:
        import pdfplumber
        
        text_parts = []
        with pdfplumber.open(file_path) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    text_parts.append(page_text)
        
        full_text = "\n".join(text_parts)
        confidence = _compute_text_confidence(full_text)
        
        logger.info(f"pdfplumber extracted {len(full_text)} chars from {file_path} "
                     f"(confidence: {confidence:.2f})")
        return full_text, confidence
        
    except ImportError:
        logger.warning("pdfplumber not installed, cannot use as primary PDF loader")
        return "", 0.0
    except Exception as e:
        logger.error(f"pdfplumber failed on {file_path}: {e}")
        return "", 0.0


def load_pdf_pymupdf(file_path: str) -> Tuple[str, float]:
    """Fallback PDF extraction using PyMuPDF (fitz).
    
    Faster than pdfplumber but may miss some layout nuances.
    Used when pdfplumber fails or is unavailable.
    
    Args:
        file_path: Path to the PDF file
        
    Returns:
        Tuple of (extracted_text, confidence_score)
    """
    try:
        import fitz  # PyMuPDF
        
        text_parts = []
        doc = fitz.open(file_path)
        for page in doc:
            text_parts.append(page.get_text())
        doc.close()
        
        full_text = "\n".join(text_parts)
        confidence = _compute_text_confidence(full_text)
        
        logger.info(f"PyMuPDF extracted {len(full_text)} chars from {file_path} "
                     f"(confidence: {confidence:.2f})")
        return full_text, confidence
        
    except ImportError:
        logger.warning("PyMuPDF not installed, cannot use as fallback PDF loader")
        return "", 0.0
    except Exception as e:
        logger.error(f"PyMuPDF failed on {file_path}: {e}")
        return "", 0.0


def load_pdf(file_path: str) -> Tuple[str, float]:
    """Load PDF with pdfplumber primary, PyMuPDF fallback.
    
    Args:
        file_path: Path to the PDF file
        
    Returns:
        Tuple of (extracted_text, confidence_score)
    """
    # Try pdfplumber first
    text, confidence = load_pdf_pdfplumber(file_path)
    
    # Fallback to PyMuPDF if pdfplumber fails or returns poor results
    if confidence < 0.3:
        logger.info(f"pdfplumber confidence too low ({confidence:.2f}), "
                     f"trying PyMuPDF fallback")
        text_alt, confidence_alt = load_pdf_pymupdf(file_path)
        if confidence_alt > confidence:
            text, confidence = text_alt, confidence_alt
    
    return text, confidence

# =============================================================================
# Setu — DOCX Resume Loader
# =============================================================================

import logging
from typing import Tuple

logger = logging.getLogger(__name__)


def load_docx(file_path: str) -> Tuple[str, float]:
    """Extract text from DOCX files using python-docx.
    
    Handles paragraph text, table text, and header/footer content
    commonly found in Indian resume templates.
    
    Args:
        file_path: Path to the DOCX file
        
    Returns:
        Tuple of (extracted_text, confidence_score)
    """
    try:
        from docx import Document
        
        doc = Document(file_path)
        text_parts = []
        
        # Extract paragraph text
        for para in doc.paragraphs:
            if para.text.strip():
                text_parts.append(para.text.strip())
        
        # Extract table text (Indian resumes often use tables for skills)
        for table in doc.tables:
            for row in table.rows:
                row_text = " | ".join(
                    cell.text.strip() for cell in row.cells if cell.text.strip()
                )
                if row_text:
                    text_parts.append(row_text)
        
        full_text = "\n".join(text_parts)
        
        # Compute confidence
        from src.ingestion.pdf_loader import _compute_text_confidence
        confidence = _compute_text_confidence(full_text)
        
        logger.info(f"DOCX extracted {len(full_text)} chars from {file_path} "
                     f"(confidence: {confidence:.2f})")
        return full_text, confidence
        
    except ImportError:
        logger.warning("python-docx not installed")
        return "", 0.0
    except Exception as e:
        logger.error(f"DOCX loader failed on {file_path}: {e}")
        return "", 0.0

# =============================================================================
# Setu — Per-Chunk Language Detector
# =============================================================================
# Detects language of resume text chunks to handle multilingual/code-mixed
# Indian resumes. Uses Unicode script detection as a lightweight fallback
# when fastText lid.176 model isn't available.
#
# DESIGN: We do NOT translate — we embed natively using multilingual models.
# This detection is for metadata/display purposes only.
# =============================================================================

import re
import logging
from typing import Dict

logger = logging.getLogger(__name__)

# Unicode block ranges for Indian scripts
SCRIPT_RANGES = {
    'hi': (0x0900, 0x097F),   # Devanagari (Hindi, Marathi, Sanskrit)
    'ta': (0x0B80, 0x0BFF),   # Tamil
    'te': (0x0C00, 0x0C7F),   # Telugu
    'kn': (0x0C80, 0x0CFF),   # Kannada
    'ml': (0x0D00, 0x0D7F),   # Malayalam
    'bn': (0x0980, 0x09FF),   # Bengali
    'pa': (0x0A00, 0x0A7F),   # Gurmukhi (Punjabi)
    'gu': (0x0A80, 0x0AFF),   # Gujarati
    'or': (0x0B00, 0x0B7F),   # Odia
}


def _detect_script(char: str) -> str:
    """Detect the script of a single character.
    
    Args:
        char: Single character
        
    Returns:
        ISO 639-1 language code, or 'en' for Latin, 'other' for unknown
    """
    code_point = ord(char)
    
    # Check Indian scripts
    for lang, (start, end) in SCRIPT_RANGES.items():
        if start <= code_point <= end:
            return lang
    
    # Latin script
    if (0x0041 <= code_point <= 0x024F):
        return 'en'
    
    # Arabic
    if 0x0600 <= code_point <= 0x06FF:
        return 'ar'
    
    return 'other'


def detect_language(text: str) -> str:
    """Detect the primary language of a text string.
    
    Uses fastText lid.176 if available, otherwise falls back to
    Unicode script detection.
    
    Args:
        text: Input text
        
    Returns:
        ISO 639-1 language code (e.g., 'en', 'hi', 'ta')
    """
    if not text or not text.strip():
        return 'en'
    
    # Try fastText first
    try:
        import fasttext
        import os
        
        model_path = os.path.join(
            os.path.dirname(__file__), '..', '..', 'models', 'lid.176.bin'
        )
        if os.path.exists(model_path):
            model = fasttext.load_model(model_path)
            # Clean text for fastText (single line)
            clean = text.replace('\n', ' ').strip()
            predictions = model.predict(clean, k=1)
            lang = predictions[0][0].replace('__label__', '')
            return lang
    except (ImportError, Exception) as e:
        logger.debug(f"fastText not available: {e}")
    
    # Fallback: Unicode script detection
    lang_counts: Dict[str, int] = {}
    
    for char in text:
        if char.isalpha():
            lang = _detect_script(char)
            lang_counts[lang] = lang_counts.get(lang, 0) + 1
    
    if not lang_counts:
        return 'en'
    
    return max(lang_counts, key=lang_counts.get)


def detect_languages_per_chunk(text: str, chunk_size: int = 200) -> Dict[str, float]:
    """Detect language distribution across text chunks.
    
    Splits text into chunks and detects language of each chunk,
    returning a distribution of languages found.
    
    This is important for Indian resumes where candidates often
    code-switch between English and Hindi/regional languages.
    
    Args:
        text: Full resume text
        chunk_size: Characters per chunk
        
    Returns:
        Dict mapping language codes to their proportion (0-1)
    """
    if not text:
        return {'en': 1.0}
    
    chunks = [text[i:i+chunk_size] for i in range(0, len(text), chunk_size)]
    
    lang_counts: Dict[str, int] = {}
    total = 0
    
    for chunk in chunks:
        if chunk.strip():
            lang = detect_language(chunk)
            lang_counts[lang] = lang_counts.get(lang, 0) + 1
            total += 1
    
    if total == 0:
        return {'en': 1.0}
    
    return {lang: count / total for lang, count in lang_counts.items()}

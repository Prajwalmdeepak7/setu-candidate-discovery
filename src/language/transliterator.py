# =============================================================================
# Setu — Display Transliterator for Non-Latin Scripts
# =============================================================================
# Normalizes names/skills written in Devanagari/other scripts to Latin
# for DISPLAY purposes only. Never alters embedding input.
# =============================================================================

import logging
from typing import Optional

logger = logging.getLogger(__name__)


def transliterate_for_display(
    text: str, 
    source_script: str = 'devanagari'
) -> str:
    """Transliterate non-Latin text to Latin script for display.
    
    IMPORTANT: This is ONLY for display/export. The original text is
    always used for embeddings to preserve multilingual semantic matching.
    
    Args:
        text: Input text possibly containing non-Latin characters
        source_script: Source script hint ('devanagari', 'tamil', etc.)
        
    Returns:
        Transliterated text in Latin script, or original if already Latin
    """
    if not text:
        return text
    
    # Check if text is already mostly Latin
    latin_chars = sum(1 for c in text if c.isascii() and c.isalpha())
    total_alpha = sum(1 for c in text if c.isalpha())
    
    if total_alpha == 0 or (latin_chars / total_alpha) > 0.8:
        return text  # Already Latin, no transliteration needed
    
    # Try indic-transliteration library
    try:
        from indic_transliteration import sanscript
        from indic_transliteration.sanscript import transliterate
        
        script_map = {
            'devanagari': sanscript.DEVANAGARI,
            'tamil': sanscript.TAMIL,
            'telugu': sanscript.TELUGU,
            'kannada': sanscript.KANNADA,
            'malayalam': sanscript.MALAYALAM,
            'bengali': sanscript.BENGALI,
            'gurmukhi': sanscript.GURMUKHI,
            'gujarati': sanscript.GUJARATI,
        }
        
        source = script_map.get(source_script, sanscript.DEVANAGARI)
        result = transliterate(text, source, sanscript.IAST)
        
        return result
        
    except ImportError:
        logger.debug("indic-transliteration not installed, returning original")
        return text
    except Exception as e:
        logger.debug(f"Transliteration failed: {e}")
        return text

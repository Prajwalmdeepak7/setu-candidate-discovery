# =============================================================================
# Setu — Domain Relevance Scorer
# =============================================================================

import re
import logging
from typing import Optional

logger = logging.getLogger(__name__)


def compute_domain_score(
    candidate_experience_text: str,
    jd_domain_context: str,
    encoder=None
) -> float:
    """Compute domain relevance between candidate history and JD domain.
    
    Uses embedding similarity when encoder is available, otherwise
    falls back to keyword overlap ratio.
    
    Args:
        candidate_experience_text: Combined text from candidate's experience
        jd_domain_context: JD's domain context description
        encoder: SetuEncoder instance (optional)
        
    Returns:
        Domain relevance score [0, 1]
    """
    if not candidate_experience_text or not jd_domain_context:
        return 0.0
    
    # Try embedding-based similarity
    if encoder is not None:
        try:
            score = encoder.similarity(candidate_experience_text, jd_domain_context)
            return max(0.0, min(1.0, score))
        except Exception as e:
            logger.debug(f"Encoder similarity failed: {e}")
    
    # Fallback: keyword overlap
    return _keyword_overlap_score(candidate_experience_text, jd_domain_context)


def _keyword_overlap_score(text1: str, text2: str) -> float:
    """Compute keyword overlap ratio between two texts.
    
    Extracts significant words (length > 3, non-stopwords) and
    computes Jaccard-like overlap.
    """
    STOPWORDS = {
        'the', 'and', 'for', 'with', 'that', 'this', 'from', 'have',
        'has', 'had', 'are', 'was', 'were', 'been', 'being', 'will',
        'would', 'could', 'should', 'shall', 'can', 'may', 'might',
        'must', 'need', 'used', 'using', 'also', 'well', 'just',
        'about', 'into', 'over', 'such', 'than', 'them', 'then',
        'they', 'their', 'there', 'these', 'those', 'what', 'when',
        'where', 'which', 'while', 'who', 'whom', 'whose', 'work',
        'working', 'worked', 'experience', 'year', 'years', 'team',
    }
    
    def extract_keywords(text):
        words = re.findall(r'\b[a-zA-Z]{3,}\b', text.lower())
        return set(w for w in words if w not in STOPWORDS)
    
    kw1 = extract_keywords(text1)
    kw2 = extract_keywords(text2)
    
    if not kw1 or not kw2:
        return 0.0
    
    intersection = kw1 & kw2
    union = kw1 | kw2
    
    # Modified Jaccard: weight by size of JD keywords matched
    if not kw2:
        return 0.0
    
    recall = len(intersection) / len(kw2)  # How many JD keywords are covered
    jaccard = len(intersection) / len(union) if union else 0.0
    
    # Blend recall and Jaccard
    return 0.6 * recall + 0.4 * jaccard

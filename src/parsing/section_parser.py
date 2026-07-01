# =============================================================================
# Setu — Section Parser with Fuzzy Header-Alias Resolution
# =============================================================================
# PURPOSE: Indian resumes use wildly inconsistent section headers.
# "Technical Proficiencies", "IT Skills", "Areas of Expertise" all mean the
# same thing. This module maps them to canonical sections via fuzzy matching.
#
# UNIQUENESS: Unlike simple keyword matching in typical ATS systems, Setu
# uses token-sort-ratio fuzzy matching to handle:
#   - Reordered words ("Skills Technical" matches "Technical Skills")
#   - Partial matches ("Prof Experience" matches "Professional Experience")
#   - Indian resume conventions ("Educational Qualifications" → education)
# =============================================================================

import re
import logging
from typing import Dict, List, Tuple

logger = logging.getLogger(__name__)

# Comprehensive alias dictionary for Indian resume section headers
# Each canonical section maps to a list of known aliases
SECTION_ALIASES: Dict[str, List[str]] = {
    "contact": [
        "personal details", "personal information", "contact details",
        "contact information", "contact info", "personal info",
        "personal data", "bio data", "biodata",
    ],
    "summary": [
        "career objective", "professional summary", "objective",
        "profile summary", "about me", "career summary", "summary",
        "professional objective", "career goal", "profile",
        "introduction", "executive summary", "overview",
    ],
    "skills": [
        "technical skills", "technical proficiencies", "it skills",
        "areas of expertise", "core competencies", "key skills",
        "professional skills", "skill set", "skills",
        "technologies known", "tools and technologies", "tech stack",
        "competencies", "technical competencies", "programming skills",
        "software skills", "computer skills", "technical expertise",
        "skills and expertise", "domain skills",
    ],
    "experience": [
        "work experience", "professional experience", "employment history",
        "career history", "experience summary", "work history",
        "job experience", "experience", "professional background",
        "employment details", "career experience", "positions held",
        "professional career", "working experience",
    ],
    "education": [
        "education", "educational qualifications", "academic details",
        "qualifications", "educational background", "academic record",
        "academic qualifications", "education details", "academics",
        "scholastic record", "educational details",
    ],
    "certifications": [
        "certifications", "certifications and awards",
        "professional certifications", "licenses and certifications",
        "training and certifications", "certificates",
        "certifications & awards", "licenses & certifications",
        "training & certifications", "awards and certifications",
        "achievements", "awards", "honors",
    ],
    "projects": [
        "projects", "academic projects", "major projects",
        "personal projects", "project work", "key projects",
        "project details", "notable projects", "project experience",
        "portfolio", "portfolio projects",
    ],
}

# Flatten for reverse lookup
_ALIAS_TO_CANONICAL: Dict[str, str] = {}
for section, aliases in SECTION_ALIASES.items():
    for alias in aliases:
        _ALIAS_TO_CANONICAL[alias.lower()] = section

# Minimum fuzzy match score to consider a header match
FUZZY_THRESHOLD = 70


def _fuzzy_match_header(header: str) -> Tuple[str, int]:
    """Match a header string to a canonical section using fuzzy matching.
    
    Uses rapidfuzz's token_sort_ratio which is order-insensitive:
    "Skills Technical" will match "Technical Skills" with high score.
    
    Args:
        header: Raw header text from resume
        
    Returns:
        Tuple of (canonical_section, match_score)
    """
    header_clean = header.lower().strip()
    
    # Exact match first (fast path)
    if header_clean in _ALIAS_TO_CANONICAL:
        return _ALIAS_TO_CANONICAL[header_clean], 100
    
    # Fuzzy match
    best_match = "unknown"
    best_score = 0
    
    try:
        from rapidfuzz import fuzz
        
        for alias, canonical in _ALIAS_TO_CANONICAL.items():
            score = fuzz.token_sort_ratio(header_clean, alias)
            if score > best_score:
                best_score = score
                best_match = canonical
    except ImportError:
        # Fallback: simple substring containment
        logger.warning("rapidfuzz not installed, using substring matching")
        for alias, canonical in _ALIAS_TO_CANONICAL.items():
            if alias in header_clean or header_clean in alias:
                best_score = 80
                best_match = canonical
                break
    
    if best_score >= FUZZY_THRESHOLD:
        return best_match, best_score
    
    return "unknown", best_score


def _detect_headers(text: str) -> List[Tuple[int, str, str]]:
    """Detect section headers in resume text.
    
    Headers are identified by patterns common in Indian resumes:
    - ALL CAPS lines (e.g., "WORK EXPERIENCE")
    - Lines ending with colon (e.g., "Skills:")
    - Short lines (< 60 chars) that are bold-formatted or standalone
    - Lines with special formatting (dashes, equals signs)
    
    Args:
        text: Full resume text
        
    Returns:
        List of (line_index, raw_header, canonical_section) tuples
    """
    lines = text.split('\n')
    headers = []
    
    for i, line in enumerate(lines):
        stripped = line.strip()
        
        if not stripped or len(stripped) < 2:
            continue
        
        # Skip lines that are too long to be headers
        if len(stripped) > 80:
            continue
        
        is_header = False
        
        # Pattern 1: ALL CAPS (common in Indian resumes)
        alpha_chars = [c for c in stripped if c.isalpha()]
        if (len(alpha_chars) >= 3 and 
            all(c.isupper() for c in alpha_chars) and
            len(stripped) < 60):
            is_header = True
        
        # Pattern 2: Line ending with colon
        if stripped.endswith(':') and len(stripped) < 50:
            is_header = True
        
        # Pattern 3: Decorated headers (---, ===, ***)
        if re.match(r'^[-=*]{3,}\s*$', stripped):
            # This is a separator, check next non-empty line
            continue
        
        # Pattern 4: Header with decoration removed
        cleaned = re.sub(r'[-=*:_|#]+', '', stripped).strip()
        if cleaned and len(cleaned) < 50:
            # Check if this matches a known header
            section, score = _fuzzy_match_header(cleaned)
            if score >= FUZZY_THRESHOLD:
                headers.append((i, stripped, section))
                continue
        
        if is_header:
            section, score = _fuzzy_match_header(stripped.rstrip(':'))
            if score >= FUZZY_THRESHOLD:
                headers.append((i, stripped, section))
    
    return headers


def parse_sections(text: str) -> Dict[str, str]:
    """Parse resume text into canonical sections.
    
    The core parsing algorithm:
    1. Detect headers using multiple heuristic patterns
    2. Map each header to a canonical section via fuzzy matching
    3. Extract text between consecutive headers as section content
    4. If no headers found, fall back to heuristic classifier
    
    Args:
        text: Full resume text
        
    Returns:
        Dict mapping canonical section names to their text content.
        Always includes 'full_text' key with the complete text.
    """
    sections: Dict[str, str] = {"full_text": text}
    
    if not text or not text.strip():
        return sections
    
    lines = text.split('\n')
    headers = _detect_headers(text)
    
    if not headers:
        logger.info("No headers detected, using heuristic fallback")
        from src.parsing.fallback_classifier import classify_sections_heuristic
        fallback = classify_sections_heuristic(text)
        sections.update(fallback)
        return sections
    
    # Sort headers by line position
    headers.sort(key=lambda x: x[0])
    
    # Extract text between consecutive headers
    for idx, (line_num, raw_header, section) in enumerate(headers):
        # Start: line after the header
        start = line_num + 1
        
        # End: line before next header, or end of document
        if idx + 1 < len(headers):
            end = headers[idx + 1][0]
        else:
            end = len(lines)
        
        # Extract section content
        section_text = '\n'.join(lines[start:end]).strip()
        
        # If section already exists, append (handles duplicate headers)
        if section in sections and sections[section]:
            sections[section] += '\n' + section_text
        else:
            sections[section] = section_text
    
    # Handle text before first header as potential contact/summary info
    first_header_line = headers[0][0] if headers else len(lines)
    preamble = '\n'.join(lines[:first_header_line]).strip()
    if preamble:
        if "contact" not in sections:
            sections["contact"] = preamble
        elif "summary" not in sections:
            sections["summary"] = preamble
    
    logger.info(f"Parsed {len(sections) - 1} sections: "
                f"{[s for s in sections if s != 'full_text']}")
    
    return sections

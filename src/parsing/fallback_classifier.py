# =============================================================================
# Setu — Heuristic Fallback Section Classifier
# =============================================================================
# Used when no section headers are detected (e.g., minimalist resumes,
# plain-text dumps). Uses regex patterns and keyword density to guess
# which part of the resume corresponds to which canonical section.
# =============================================================================

import re
import logging
from typing import Dict

logger = logging.getLogger(__name__)

# Regex patterns for detecting content types
EMAIL_PATTERN = re.compile(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}')
PHONE_PATTERN = re.compile(r'(?:\+91[\s-]?)?(?:\d[\s-]?){10}')
DATE_RANGE_PATTERN = re.compile(
    r'(?:(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*[\s.\',-]*\d{2,4}'
    r'|(?:19|20)\d{2})'
    r'\s*[-–—to]+\s*'
    r'(?:(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*[\s.\',-]*\d{2,4}'
    r'|(?:19|20)\d{2}|[Pp]resent|[Cc]urrent|[Tt]ill\s*[Dd]ate)',
    re.IGNORECASE
)
DEGREE_PATTERN = re.compile(
    r'\b(?:B\.?Tech|B\.?E\.?|M\.?Tech|M\.?E\.?|B\.?Sc|M\.?Sc|MBA|BCA|MCA|'
    r'Ph\.?D|B\.?Com|B\.?A\.?|BBA|Diploma|Bachelor|Master|Doctorate)\b',
    re.IGNORECASE
)
URL_PATTERN = re.compile(r'(?:https?://|www\.)\S+|linkedin\.com|github\.com', re.IGNORECASE)

# Technical skill indicators
SKILL_INDICATORS = {
    'python', 'java', 'javascript', 'react', 'angular', 'node', 'sql',
    'aws', 'docker', 'kubernetes', 'git', 'html', 'css', 'mongodb',
    'postgresql', 'redis', 'kafka', 'tensorflow', 'pytorch', 'django',
    'flask', 'spring', 'android', 'ios', 'flutter', 'kotlin', 'swift',
    'c++', 'c#', 'golang', 'rust', 'typescript', 'vue', 'graphql',
    'linux', 'jenkins', 'terraform', 'ansible', 'tableau', 'power bi',
    'machine learning', 'deep learning', 'nlp', 'data science',
}


def classify_sections_heuristic(text: str) -> Dict[str, str]:
    """Classify resume text into sections using regex/heuristic patterns.
    
    This is the fallback when no section headers are detected. It analyzes
    each paragraph/chunk of text and assigns it to the most likely section
    based on content patterns.
    
    Strategy:
    - Lines with email/phone/URL → contact
    - Lines with degree keywords → education
    - Lines with date ranges + company-like text → experience
    - Lines dense with technical terms → skills
    - Short paragraphs near the top → summary
    - Remaining structured text → projects
    
    Args:
        text: Full resume text with no detectable headers
        
    Returns:
        Dict mapping canonical section names to text content
    """
    sections: Dict[str, str] = {}
    
    # Split into paragraphs (double newline or significant gaps)
    paragraphs = re.split(r'\n\s*\n', text)
    if len(paragraphs) <= 1:
        # Try single newline splitting
        paragraphs = text.split('\n')
    
    contact_lines = []
    summary_lines = []
    skill_lines = []
    experience_lines = []
    education_lines = []
    project_lines = []
    
    for para in paragraphs:
        para = para.strip()
        if not para:
            continue
        
        para_lower = para.lower()
        
        # Contact detection: email, phone, URLs
        has_email = bool(EMAIL_PATTERN.search(para))
        has_phone = bool(PHONE_PATTERN.search(para))
        has_url = bool(URL_PATTERN.search(para))
        
        if has_email or has_phone:
            contact_lines.append(para)
            # If this paragraph has more content, it might also be summary
            if len(para) > 100:
                summary_lines.append(para)
            continue
        
        # Education detection
        if DEGREE_PATTERN.search(para):
            education_lines.append(para)
            continue
        
        # Experience detection: date ranges with descriptive text
        if DATE_RANGE_PATTERN.search(para):
            experience_lines.append(para)
            continue
        
        # Skills detection: high density of technical terms
        words = set(re.findall(r'\b\w+\b', para_lower))
        skill_overlap = words.intersection(SKILL_INDICATORS)
        
        # Skill-dense: many technical terms, or comma/pipe-separated list
        is_skill_list = (
            len(skill_overlap) >= 3 or
            (len(skill_overlap) >= 1 and ('|' in para or para.count(',') >= 3))
        )
        
        if is_skill_list:
            skill_lines.append(para)
            continue
        
        # Short early text → likely summary/objective
        if len(para) < 300 and not experience_lines:
            summary_lines.append(para)
        else:
            # Default: could be project descriptions or misc content
            project_lines.append(para)
    
    # Assemble sections
    if contact_lines:
        sections["contact"] = '\n'.join(contact_lines)
    if summary_lines:
        sections["summary"] = '\n'.join(summary_lines)
    if skill_lines:
        sections["skills"] = '\n'.join(skill_lines)
    if experience_lines:
        sections["experience"] = '\n'.join(experience_lines)
    if education_lines:
        sections["education"] = '\n'.join(education_lines)
    if project_lines:
        sections["projects"] = '\n'.join(project_lines)
    
    logger.info(f"Heuristic classifier found sections: {list(sections.keys())}")
    
    return sections

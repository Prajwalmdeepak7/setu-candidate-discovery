# =============================================================================
# Setu — Contextual Experience Weighting
# =============================================================================
# Implements recency-decay, seniority alignment, tenure stability,
# and career trajectory analysis.
#
# UNIQUENESS: Most ATS systems treat all experience equally. Setu applies
# exponential recency decay so recent skill usage matters more, and
# computes career trajectory vectors to detect ascending vs lateral moves.
# =============================================================================

import datetime
import math
import logging
from typing import List, Optional

from src.models import WorkExperience

logger = logging.getLogger(__name__)

# Seniority level ordinals for comparison
SENIORITY_LEVELS = {
    'intern': 0, 'internship': 0, 'trainee': 0, 'apprentice': 0, 'fresher': 0,
    'junior': 1, 'jr': 1, 'associate': 1, 'entry': 1,
    'mid': 2, 'mid-level': 2, 'intermediate': 2,
    'senior': 3, 'sr': 3, 'lead': 4, 'tech lead': 4, 'team lead': 4,
    'principal': 4, 'staff': 4,
    'manager': 5, 'engineering manager': 5, 'product manager': 5,
    'director': 6, 'senior director': 6,
    'vp': 7, 'vice president': 7, 'svp': 7,
    'cto': 8, 'ceo': 8, 'cio': 8, 'co-founder': 8, 'founder': 8,
}


def compute_recency_weight(
    skill_last_used_date: Optional[datetime.date],
    half_life_years: float = 3.0,
    min_weight: float = 0.1
) -> float:
    """Exponential recency-decay weight for skill usage.
    
    Formula: weight = max(min_weight, 2^(-years_ago / half_life))
    
    A skill used today gets weight 1.0.
    A skill used half_life years ago gets weight 0.5.
    Very old skills floor at min_weight.
    
    Args:
        skill_last_used_date: When the skill was last used (None = now)
        half_life_years: Years for weight to halve
        min_weight: Floor weight for very old experience
        
    Returns:
        Weight in [min_weight, 1.0]
    """
    if skill_last_used_date is None:
        return 1.0  # Currently in use
    
    today = datetime.date.today()
    years_ago = (today - skill_last_used_date).days / 365.25
    
    if years_ago <= 0:
        return 1.0
    
    weight = math.pow(2, -years_ago / half_life_years)
    return max(min_weight, weight)


def _infer_seniority_level(title: str) -> int:
    """Infer seniority level from a job title string.
    
    Args:
        title: Job title (e.g., "Senior Software Engineer")
        
    Returns:
        Ordinal seniority level (0-8)
    """
    if not title:
        return 2  # Default to mid-level
    
    title_lower = title.lower().strip()
    
    # Check from most specific to least specific
    for keyword, level in sorted(
        SENIORITY_LEVELS.items(), key=lambda x: len(x[0]), reverse=True
    ):
        if keyword in title_lower:
            return level
    
    return 2  # Default mid-level


def compute_seniority_alignment(
    candidate_titles: List[str],
    jd_seniority: str
) -> str:
    """Compare candidate's designation history with JD-implied seniority.
    
    Args:
        candidate_titles: List of job titles (most recent first)
        jd_seniority: JD seniority level string (e.g., "senior", "mid")
        
    Returns:
        'match', 'over-qualified', or 'under-qualified'
    """
    if not candidate_titles:
        return "unknown"
    
    # Get candidate's highest/most recent seniority
    candidate_levels = [_infer_seniority_level(t) for t in candidate_titles]
    candidate_max = max(candidate_levels) if candidate_levels else 2
    candidate_recent = candidate_levels[0] if candidate_levels else 2
    
    # Use the higher of max and recent
    candidate_level = max(candidate_max, candidate_recent)
    
    # Get JD seniority level
    jd_level = _infer_seniority_level(jd_seniority)
    
    diff = candidate_level - jd_level
    
    if abs(diff) <= 1:
        return "match"
    elif diff > 1:
        return "over-qualified"
    else:
        return "under-qualified"


def compute_tenure_stability(experiences: List[WorkExperience]) -> float:
    """Compute average tenure across all positions.
    
    DESIGN NOTE: This is an INFORMATIONAL metric, NOT a penalty.
    Short tenures are not automatically negative — they could indicate
    contract work, startup experience, or career growth.
    
    Args:
        experiences: List of work experience entries
        
    Returns:
        Average tenure in months (0 if no experience)
    """
    if not experiences:
        return 0.0
    
    durations = [exp.duration_months for exp in experiences if exp.duration_months > 0]
    
    if not durations:
        return 0.0
    
    return sum(durations) / len(durations)


def compute_career_trajectory(experiences: List[WorkExperience]) -> str:
    """Detect career progression pattern from job title history.
    
    Analyzes the sequence of job titles to determine if the candidate
    shows ascending (growth), lateral (same level), descending, or
    mixed career movement.
    
    Args:
        experiences: List of work experiences (should be chronological)
        
    Returns:
        'ascending', 'lateral', 'descending', or 'mixed'
    """
    if len(experiences) < 2:
        return "insufficient_data"
    
    # Get seniority levels in chronological order
    levels = []
    for exp in reversed(experiences):  # Reverse to get chronological
        level = _infer_seniority_level(exp.title)
        levels.append(level)
    
    if len(levels) < 2:
        return "insufficient_data"
    
    # Count transitions
    ascending = 0
    lateral = 0
    descending = 0
    
    for i in range(1, len(levels)):
        diff = levels[i] - levels[i-1]
        if diff > 0:
            ascending += 1
        elif diff < 0:
            descending += 1
        else:
            lateral += 1
    
    total = ascending + lateral + descending
    if total == 0:
        return "lateral"
    
    if ascending / total >= 0.6:
        return "ascending"
    elif descending / total >= 0.6:
        return "descending"
    elif lateral / total >= 0.6:
        return "lateral"
    else:
        return "mixed"

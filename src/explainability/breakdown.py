# =============================================================================
# Setu — Explainability: Score Breakdown Generator
# =============================================================================
# Generates human-readable breakdowns and template-based justifications.
# The LLM narrator is separate (narrator.py) and NEVER affects scores.
# =============================================================================

import logging
from typing import Dict, Any

from src.models import ScoreBreakdown

logger = logging.getLogger(__name__)


def generate_breakdown(scores: ScoreBreakdown) -> Dict[str, Any]:
    """Generate a human-readable breakdown of all sub-scores.
    
    Args:
        scores: Computed ScoreBreakdown
        
    Returns:
        Dict with formatted breakdown data
    """
    return {
        "final_score": round(scores.final_score, 4),
        "sub_scores": {
            "skill_match": round(scores.skill_score, 4),
            "experience": round(scores.experience_score, 4),
            "domain_relevance": round(scores.domain_score, 4),
            "education": round(scores.education_score, 4),
            "project_relevance": round(scores.project_score, 4),
        },
        "confidence_multiplier": round(scores.confidence_multiplier, 4),
        "matched_skills": scores.matched_skills,
        "partially_matched_skills": [
            {"jd_skill": jd, "resume_skill": res, "proximity": round(prox, 3)}
            for jd, res, prox in scores.partially_matched_skills
        ],
        "missing_skills": scores.missing_skills,
        "top_3_matched": scores.top_matched,
        "top_3_gaps": scores.top_gaps,
        "informational": {
            "avg_tenure_months": round(scores.tenure_stability_signal, 1),
            "seniority_alignment": scores.seniority_alignment,
            "career_trajectory": scores.career_trajectory,
        },
    }


def _score_tier(score: float) -> str:
    """Classify a score into a human-readable tier."""
    if score >= 0.75:
        return "strong"
    elif score >= 0.5:
        return "moderate"
    else:
        return "limited"


def generate_justification(scores: ScoreBreakdown, candidate_name: str) -> str:
    """Generate a one-line natural-language justification.
    
    This is a TEMPLATE-BASED justification — no LLM, fully deterministic.
    Fast and always available regardless of API keys.
    
    CRITICAL: This function NEVER influences the score. It is a post-hoc
    narration of the already-computed numeric breakdown.
    
    Args:
        scores: Computed ScoreBreakdown
        candidate_name: Candidate's display name
        
    Returns:
        One-line justification string
    """
    name = candidate_name or "Candidate"
    tier = _score_tier(scores.final_score)
    
    # Build justification from components
    parts = []
    
    # Skill match
    skill_tier = _score_tier(scores.skill_score)
    if scores.matched_skills:
        top = ", ".join(scores.top_matched[:3])
        parts.append(f"{skill_tier} skill alignment (matched: {top})")
    else:
        parts.append(f"{skill_tier} skill alignment")
    
    # Gaps
    if scores.top_gaps:
        gaps = ", ".join(scores.top_gaps[:2])
        parts.append(f"gaps in {gaps}")
    
    # Experience
    exp_tier = _score_tier(scores.experience_score)
    parts.append(f"{exp_tier} experience relevance")
    
    # Seniority
    if scores.seniority_alignment == "match":
        parts.append("seniority level matches")
    elif scores.seniority_alignment == "over-qualified":
        parts.append("may be over-qualified")
    elif scores.seniority_alignment == "under-qualified":
        parts.append("seniority below target")
    
    justification = f"{name}: {'; '.join(parts)}. Overall: {tier} fit ({scores.final_score:.2f})."
    
    return justification

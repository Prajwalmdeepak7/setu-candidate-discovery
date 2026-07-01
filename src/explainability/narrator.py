# =============================================================================
# Setu — Optional LLM Narrator (Post-Hoc Justification)
# =============================================================================
# CRITICAL DESIGN SEPARATION:
# ─────────────────────────────────────────────────────────────────────
# This module is STRICTLY a post-hoc narration layer.
# 
# It receives the ALREADY-COMPUTED ScoreBreakdown and generates a
# human-friendly narrative sentence. It NEVER influences, modifies,
# or alters the deterministic score in any way.
#
# If no API key is configured, the system gracefully falls back to
# the template-based justification in breakdown.py.
#
# The LLM call is entirely optional and disabled by default.
# ─────────────────────────────────────────────────────────────────────
# =============================================================================

import os
import logging
from typing import Optional

from src.models import ScoreBreakdown
from src.explainability.breakdown import generate_justification

logger = logging.getLogger(__name__)


def generate_llm_justification(
    scores: ScoreBreakdown,
    candidate_name: str,
    api_key: Optional[str] = None
) -> str:
    """Generate LLM-narrated justification via Anthropic API.
    
    CRITICAL: This function is STRICTLY post-hoc narration.
    It receives the already-computed ScoreBreakdown and generates a
    human-friendly sentence. It NEVER influences or alters the 
    deterministic score. The scores are immutable at this point.
    
    If no API key is provided or the call fails, falls back to the
    deterministic template-based justification.
    
    Args:
        scores: Already-computed, immutable ScoreBreakdown
        candidate_name: Candidate's display name
        api_key: Anthropic API key (optional, reads ANTHROPIC_API_KEY env var)
        
    Returns:
        Natural-language justification string
    """
    # Resolve API key
    key = api_key or os.environ.get('ANTHROPIC_API_KEY')
    
    if not key:
        logger.debug("No Anthropic API key, using template justification")
        return generate_justification(scores, candidate_name)
    
    try:
        import httpx
        
        # Build the prompt with the numeric breakdown
        # The LLM's ONLY job is to narrate these numbers naturally
        prompt = _build_narration_prompt(scores, candidate_name)
        
        response = httpx.post(
            'https://api.anthropic.com/v1/messages',
            headers={
                'x-api-key': key,
                'content-type': 'application/json',
                'anthropic-version': '2023-06-01',
            },
            json={
                'model': 'claude-sonnet-4-6',
                'max_tokens': 150,
                'messages': [
                    {'role': 'user', 'content': prompt}
                ],
            },
            timeout=10.0,
        )
        
        if response.status_code == 200:
            data = response.json()
            narration = data['content'][0]['text'].strip()
            # Ensure it's a single line
            narration = ' '.join(narration.split())
            return narration
        else:
            logger.warning(f"Anthropic API returned {response.status_code}")
            return generate_justification(scores, candidate_name)
    
    except ImportError:
        logger.debug("httpx not installed, using template justification")
        return generate_justification(scores, candidate_name)
    except Exception as e:
        logger.warning(f"LLM narration failed: {e}")
        return generate_justification(scores, candidate_name)


def _build_narration_prompt(scores: ScoreBreakdown, candidate_name: str) -> str:
    """Build the prompt for LLM narration.
    
    The prompt includes ALL computed numeric values so the LLM
    narrates them rather than generating its own assessment.
    """
    matched = ', '.join(scores.top_matched) if scores.top_matched else 'none'
    gaps = ', '.join(scores.top_gaps) if scores.top_gaps else 'none'
    
    return (
        f"Generate a single concise sentence summarizing this candidate assessment. "
        f"ONLY narrate the provided numbers — do not add your own judgment.\n\n"
        f"Candidate: {candidate_name}\n"
        f"Final Score: {scores.final_score:.3f}/1.0\n"
        f"Skill Match: {scores.skill_score:.3f} | "
        f"Experience: {scores.experience_score:.3f} | "
        f"Domain: {scores.domain_score:.3f} | "
        f"Education: {scores.education_score:.3f} | "
        f"Projects: {scores.project_score:.3f}\n"
        f"Confidence: {scores.confidence_multiplier:.2f}\n"
        f"Top Matched Skills: {matched}\n"
        f"Top Skill Gaps: {gaps}\n"
        f"Seniority: {scores.seniority_alignment}\n"
        f"Career Trajectory: {scores.career_trajectory}\n\n"
        f"Write ONE sentence (max 40 words) summarizing the fit."
    )

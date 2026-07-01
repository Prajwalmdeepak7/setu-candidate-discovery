# =============================================================================
# Setu — Deterministic Multi-Factor Scoring Engine
# =============================================================================
# THE CORE of Setu. Computes candidate scores using a transparent,
# reproducible formula with configurable weights.
#
# FinalScore = (w1*S_skill + w2*S_exp + w3*S_domain + w4*S_edu + w5*S_project) * C
#
# CRITICAL DESIGN PROPERTY: DETERMINISM
# Given identical inputs and identical config weights, this function
# ALWAYS produces identical outputs. No randomness, no non-deterministic
# operations, no floating-point ordering issues.
#
# This is verified by a unit test that runs the pipeline twice and diffs.
# =============================================================================

import os
import math
import logging
from typing import Dict, List, Optional, Tuple

import yaml

from src.models import (
    ParsedResume, JobDescription, ScoreBreakdown, Education
)
from src.scoring.experience_weighting import (
    compute_recency_weight, compute_seniority_alignment,
    compute_tenure_stability, compute_career_trajectory
)
from src.scoring.domain_scorer import compute_domain_score
from src.taxonomy.skill_graph import get_skill_proximity

logger = logging.getLogger(__name__)

# Default config path
DEFAULT_CONFIG_PATH = os.path.join(
    os.path.dirname(__file__), '..', '..', 'config', 'scoring_weights.yaml'
)


def load_weights(config_path: str = None) -> Dict:
    """Load and validate scoring configuration from YAML.
    
    Args:
        config_path: Path to scoring_weights.yaml
        
    Returns:
        Dict with all configuration values
        
    Raises:
        ValueError: If weights don't sum to 1.0 (within tolerance)
    """
    if config_path is None:
        config_path = DEFAULT_CONFIG_PATH
    
    try:
        with open(config_path, 'r') as f:
            config = yaml.safe_load(f)
    except FileNotFoundError:
        logger.warning(f"Config not found at {config_path}, using defaults")
        config = {
            'scoring_weights': {
                'skill': 0.35, 'experience': 0.30, 'domain': 0.15,
                'education': 0.10, 'project': 0.10,
            },
            'recency_decay': {'half_life_years': 3.0, 'min_weight': 0.1},
            'confidence': {
                'threshold': 0.5, 'penalty_per_failed_section': 0.05,
                'min_multiplier': 0.7,
            },
            'taxonomy': {'proximity_threshold': 0.55, 'partial_credit_factor': 0.6},
            'pipeline': {'lightweight_mode': True},
        }
    
    # Validate weights sum to 1.0
    weights = config.get('scoring_weights', {})
    total = sum(weights.values())
    if abs(total - 1.0) > 0.01:
        raise ValueError(
            f"Scoring weights must sum to 1.0, got {total}: {weights}"
        )
    
    return config


def compute_skill_score(
    candidate_skills: List[str],
    jd_must_have: List[str],
    jd_nice_to_have: List[str],
    skill_graph: Dict = None,
    config: Dict = None
) -> Tuple[float, List[str], List[Tuple[str, str, float]], List[str]]:
    """Compute skill match score with partial credit via skill graph.
    
    Must-have skills are weighted 2x compared to nice-to-have.
    Partial matches from the skill graph get partial_credit_factor weight.
    
    DETERMINISM: Uses sorted iteration over skills to ensure consistent
    ordering regardless of set/dict implementation.
    
    Args:
        candidate_skills: Normalized candidate skill list
        jd_must_have: Required JD skills
        jd_nice_to_have: Optional JD skills
        skill_graph: Skill proximity graph (optional)
        config: Configuration dict
        
    Returns:
        Tuple of (score, matched_skills, partial_matches, missing_skills)
    """
    if not jd_must_have and not jd_nice_to_have:
        return 0.5, [], [], []  # No skills to match = neutral
    
    proximity_threshold = 0.55
    partial_credit = 0.6
    if config:
        taxonomy_cfg = config.get('taxonomy', {})
        proximity_threshold = taxonomy_cfg.get('proximity_threshold', 0.55)
        partial_credit = taxonomy_cfg.get('partial_credit_factor', 0.6)
    
    candidate_lower = {s.lower(): s for s in candidate_skills}
    
    matched = []
    partial_matches = []
    missing = []
    
    # Score must-have skills (weight = 2)
    must_have_score = 0.0
    must_have_total = len(jd_must_have) * 2  # Weighted
    
    for jd_skill in sorted(jd_must_have):  # Sorted for determinism
        jd_lower = jd_skill.lower()
        
        # Exact match
        if jd_lower in candidate_lower:
            matched.append(jd_skill)
            must_have_score += 2.0
            continue
        
        # Partial match via skill graph
        best_proximity = 0.0
        best_match = ""
        
        if skill_graph:
            for cand_skill in sorted(candidate_skills):  # Sorted for determinism
                prox = get_skill_proximity(jd_skill, cand_skill, skill_graph)
                if prox > best_proximity:
                    best_proximity = prox
                    best_match = cand_skill
        
        if best_proximity >= proximity_threshold:
            partial_matches.append((jd_skill, best_match, best_proximity))
            must_have_score += 2.0 * partial_credit * best_proximity
        else:
            missing.append(jd_skill)
    
    # Score nice-to-have skills (weight = 1)
    nice_score = 0.0
    nice_total = len(jd_nice_to_have)
    
    for jd_skill in sorted(jd_nice_to_have):
        jd_lower = jd_skill.lower()
        
        if jd_lower in candidate_lower:
            matched.append(jd_skill)
            nice_score += 1.0
            continue
        
        best_proximity = 0.0
        best_match = ""
        
        if skill_graph:
            for cand_skill in sorted(candidate_skills):
                prox = get_skill_proximity(jd_skill, cand_skill, skill_graph)
                if prox > best_proximity:
                    best_proximity = prox
                    best_match = cand_skill
        
        if best_proximity >= proximity_threshold:
            partial_matches.append((jd_skill, best_match, best_proximity))
            nice_score += 1.0 * partial_credit * best_proximity
        else:
            missing.append(jd_skill)
    
    # Compute final score
    total_possible = must_have_total + nice_total
    if total_possible == 0:
        return 0.5, matched, partial_matches, missing
    
    score = (must_have_score + nice_score) / total_possible
    return min(1.0, score), matched, partial_matches, missing


def compute_education_score(
    candidate_education: List[Education],
    jd_required_education: str
) -> float:
    """Score education based on degree level and field relevance.
    
    Args:
        candidate_education: List of candidate's education entries
        jd_required_education: JD's education requirement string
        
    Returns:
        Education score [0, 1]
    """
    if not candidate_education:
        return 0.2  # Some base score even without education info
    
    from src.extraction.degree_normalizer import normalize_degree, get_degree_level
    
    # Get JD required degree level
    jd_canonical = normalize_degree(jd_required_education)
    jd_level = get_degree_level(jd_canonical)
    
    # Get candidate's highest degree
    candidate_levels = []
    for edu in candidate_education:
        canonical = edu.canonical_degree or normalize_degree(edu.degree)
        level = get_degree_level(canonical)
        candidate_levels.append(level)
    
    if not candidate_levels:
        return 0.2
    
    candidate_max_level = max(candidate_levels)
    
    # Scoring logic:
    # Exact match or higher = 1.0
    # One level below = 0.7
    # Two levels below = 0.4
    # More = 0.2
    diff = candidate_max_level - jd_level
    
    if diff >= 0:
        score = 1.0  # Meets or exceeds requirement
    elif diff == -1:
        score = 0.7
    elif diff == -2:
        score = 0.4
    else:
        score = 0.2
    
    # Bonus for relevant field of study
    cs_fields = {
        'computer', 'software', 'information technology', 'it',
        'data science', 'artificial intelligence', 'electronics',
        'electrical', 'ece', 'cse', 'computer science',
    }
    
    for edu in candidate_education:
        field_lower = (edu.field_of_study or '').lower()
        if any(f in field_lower for f in cs_fields):
            score = min(1.0, score + 0.1)
            break
    
    return score


def compute_project_score(
    candidate_projects: list,
    jd_skills: List[str],
    encoder=None
) -> float:
    """Score projects by technology overlap with JD requirements.
    
    Args:
        candidate_projects: List of Project objects
        jd_skills: Combined must-have + nice-to-have skills from JD
        encoder: Optional encoder for semantic similarity
        
    Returns:
        Project relevance score [0, 1]
    """
    if not candidate_projects:
        return 0.1  # Base score
    
    if not jd_skills:
        return 0.5
    
    jd_skills_lower = {s.lower() for s in jd_skills}
    
    total_relevance = 0.0
    
    for project in candidate_projects:
        # Technology overlap
        proj_techs = {t.lower() for t in (project.technologies or [])}
        
        if proj_techs and jd_skills_lower:
            overlap = len(proj_techs & jd_skills_lower)
            tech_score = overlap / max(len(jd_skills_lower), 1)
        else:
            tech_score = 0.0
        
        # Description relevance (keyword overlap)
        if project.description and jd_skills_lower:
            desc_lower = project.description.lower()
            keyword_hits = sum(1 for s in jd_skills_lower if s in desc_lower)
            desc_score = keyword_hits / max(len(jd_skills_lower), 1)
        else:
            desc_score = 0.0
        
        total_relevance += 0.6 * tech_score + 0.4 * desc_score
    
    # Average across projects, cap at 1.0
    avg = total_relevance / len(candidate_projects)
    return min(1.0, avg * 2.5)  # Scale up since individual scores tend to be low


def compute_experience_score(
    candidate: ParsedResume,
    jd: JobDescription,
    config: Dict
) -> float:
    """Compute experience sub-score combining multiple signals.
    
    Factors:
    1. Total experience vs JD requirement (40%)
    2. Recency-weighted skill relevance (40%)
    3. Seniority alignment (20%)
    
    Args:
        candidate: Parsed resume
        jd: Structured job description
        config: Configuration dict
        
    Returns:
        Experience score [0, 1]
    """
    decay_cfg = config.get('recency_decay', {})
    half_life = decay_cfg.get('half_life_years', 3.0)
    min_weight = decay_cfg.get('min_weight', 0.1)
    
    # Factor 1: Total experience match
    candidate_years = candidate.total_experience_months / 12.0
    required_years = jd.required_experience_years or 4
    
    if candidate_years >= required_years:
        exp_match = 1.0
    elif candidate_years >= required_years * 0.5:
        exp_match = candidate_years / required_years
    else:
        exp_match = max(0.1, candidate_years / required_years)
    
    # Factor 2: Recency-weighted skill usage
    recency_scores = []
    jd_skills_lower = {s.lower() for s in jd.must_have_skills + jd.nice_to_have_skills}
    
    for exp in candidate.experience:
        for skill in exp.skills_used:
            if skill.lower() in jd_skills_lower:
                weight = compute_recency_weight(
                    exp.end_date, half_life, min_weight
                )
                recency_scores.append(weight)
    
    recency_avg = sum(recency_scores) / max(len(recency_scores), 1) if recency_scores else 0.3
    
    # Factor 3: Seniority alignment
    titles = [exp.title for exp in candidate.experience if exp.title]
    alignment = compute_seniority_alignment(titles, jd.seniority_level)
    
    seniority_score = {
        'match': 1.0,
        'over-qualified': 0.7,  # Not a hard penalty
        'under-qualified': 0.5,
        'unknown': 0.6,
    }.get(alignment, 0.6)
    
    # Combine factors
    score = 0.4 * exp_match + 0.4 * recency_avg + 0.2 * seniority_score
    return min(1.0, max(0.0, score))


def compute_confidence_multiplier(
    section_confidence: Dict[str, float],
    config: Dict
) -> float:
    """Compute the confidence multiplier C.
    
    C = max(min_multiplier, 1.0 - penalty * num_failed_sections)
    
    Key sections: skills, experience, education, contact
    
    Args:
        section_confidence: Dict of section name → confidence [0, 1]
        config: Configuration dict
        
    Returns:
        Confidence multiplier C ∈ [min_multiplier, 1.0]
    """
    conf_cfg = config.get('confidence', {})
    threshold = conf_cfg.get('threshold', 0.5)
    penalty = conf_cfg.get('penalty_per_failed_section', 0.05)
    min_mult = conf_cfg.get('min_multiplier', 0.7)
    
    key_sections = ['skills', 'experience', 'education', 'contact']
    
    failed = sum(
        1 for s in key_sections
        if section_confidence.get(s, 0.0) < threshold
    )
    
    multiplier = 1.0 - (penalty * failed)
    return max(min_mult, multiplier)


def compute_final_score(
    candidate: ParsedResume,
    jd: JobDescription,
    config_path: str = None,
    skill_graph: Dict = None,
    encoder=None
) -> ScoreBreakdown:
    """THE deterministic scoring function.
    
    FinalScore = (w1*S_skill + w2*S_exp + w3*S_domain + w4*S_edu + w5*S_project) * C
    
    CRITICAL INVARIANT: Given identical inputs and config, this function
    ALWAYS produces identical outputs across runs. Verified by unit test.
    
    No randomness. No non-deterministic operations. Sorted iterations
    ensure consistent floating-point accumulation order.
    
    Args:
        candidate: Parsed and extracted resume
        jd: Structured job description
        config_path: Path to scoring_weights.yaml
        skill_graph: Skill proximity graph
        encoder: SetuEncoder instance
        
    Returns:
        Complete ScoreBreakdown with all sub-scores and metadata
    """
    config = load_weights(config_path)
    weights = config['scoring_weights']
    
    breakdown = ScoreBreakdown()
    
    # --- S_skill: Skill match score ---
    skill_score, matched, partial, missing = compute_skill_score(
        candidate.normalized_skills,
        jd.must_have_skills,
        jd.nice_to_have_skills,
        skill_graph,
        config
    )
    breakdown.skill_score = skill_score
    breakdown.matched_skills = matched
    breakdown.partially_matched_skills = partial
    breakdown.missing_skills = missing
    breakdown.top_matched = matched[:3]
    breakdown.top_gaps = missing[:3]
    
    # --- S_exp: Experience score ---
    breakdown.experience_score = compute_experience_score(candidate, jd, config)
    
    # --- S_domain: Domain relevance ---
    exp_text = ' '.join(exp.description for exp in candidate.experience if exp.description)
    breakdown.domain_score = compute_domain_score(
        exp_text, jd.domain_context, encoder
    )
    
    # --- S_edu: Education score ---
    breakdown.education_score = compute_education_score(
        candidate.education, jd.required_education
    )
    
    # --- S_project: Project relevance ---
    all_jd_skills = jd.must_have_skills + jd.nice_to_have_skills
    breakdown.project_score = compute_project_score(
        candidate.projects, all_jd_skills, encoder
    )
    
    # --- C: Confidence multiplier ---
    breakdown.confidence_multiplier = compute_confidence_multiplier(
        candidate.section_confidence, config
    )
    
    # --- Final Score ---
    # FinalScore = (w1*S_skill + w2*S_exp + w3*S_domain + w4*S_edu + w5*S_project) * C
    weighted_sum = (
        weights['skill'] * breakdown.skill_score +
        weights['experience'] * breakdown.experience_score +
        weights['domain'] * breakdown.domain_score +
        weights['education'] * breakdown.education_score +
        weights['project'] * breakdown.project_score
    )
    
    breakdown.final_score = round(weighted_sum * breakdown.confidence_multiplier, 6)
    
    # --- Informational metrics (do NOT affect score) ---
    breakdown.tenure_stability_signal = compute_tenure_stability(candidate.experience)
    
    titles = [exp.title for exp in candidate.experience if exp.title]
    breakdown.seniority_alignment = compute_seniority_alignment(
        titles, jd.seniority_level
    )
    breakdown.career_trajectory = compute_career_trajectory(candidate.experience)
    
    logger.debug(
        f"Score for {candidate.contact.name}: "
        f"skill={breakdown.skill_score:.3f} exp={breakdown.experience_score:.3f} "
        f"domain={breakdown.domain_score:.3f} edu={breakdown.education_score:.3f} "
        f"proj={breakdown.project_score:.3f} C={breakdown.confidence_multiplier:.3f} "
        f"→ final={breakdown.final_score:.4f}"
    )
    
    return breakdown

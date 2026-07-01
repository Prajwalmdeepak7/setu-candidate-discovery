# Setu - Intelligent Candidate Discovery Engine
# Core data models shared across all modules

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple
from enum import Enum
import datetime


class CanonicalSection(Enum):
    """Canonical resume sections that all resumes are normalized to."""
    CONTACT = "contact"
    SUMMARY = "summary"
    SKILLS = "skills"
    EXPERIENCE = "experience"
    EDUCATION = "education"
    CERTIFICATIONS = "certifications"
    PROJECTS = "projects"
    UNKNOWN = "unknown"


@dataclass
class ContactInfo:
    """Structured contact information extracted from a resume."""
    name: str = ""
    email: str = ""
    phone: str = ""
    location: str = ""
    linkedin: str = ""
    github: str = ""


@dataclass
class WorkExperience:
    """A single work experience entry."""
    title: str = ""
    company: str = ""
    start_date: Optional[datetime.date] = None
    end_date: Optional[datetime.date] = None  # None means "Present"
    is_current: bool = False
    description: str = ""
    skills_used: List[str] = field(default_factory=list)
    duration_months: int = 0


@dataclass
class Education:
    """A single education entry."""
    degree: str = ""
    canonical_degree: str = ""  # Normalized degree class
    institution: str = ""
    year: Optional[int] = None
    field_of_study: str = ""
    gpa: Optional[float] = None


@dataclass
class Project:
    """A single project entry."""
    title: str = ""
    description: str = ""
    technologies: List[str] = field(default_factory=list)
    url: str = ""


@dataclass
class ParsedResume:
    """Complete parsed and structured resume — the central data object
    flowing through the Setu pipeline.
    
    DESIGN NOTE (Uniqueness): Unlike typical ATS systems that store flat
    key-value pairs, Setu preserves the full structured hierarchy with
    per-section confidence scores, enabling confidence-weighted scoring
    that degrades gracefully on poorly-formatted resumes.
    """
    file_path: str = ""
    raw_text: str = ""
    
    # Structured sections
    contact: ContactInfo = field(default_factory=ContactInfo)
    summary: str = ""
    skills: List[str] = field(default_factory=list)
    normalized_skills: List[str] = field(default_factory=list)
    experience: List[WorkExperience] = field(default_factory=list)
    education: List[Education] = field(default_factory=list)
    certifications: List[str] = field(default_factory=list)
    projects: List[Project] = field(default_factory=list)
    
    # Section-level text (raw, for embedding)
    section_texts: Dict[str, str] = field(default_factory=dict)
    
    # Per-section parse confidence [0, 1]
    section_confidence: Dict[str, float] = field(default_factory=dict)
    
    # Overall parse confidence (aggregated)
    parse_confidence: float = 1.0
    
    # Language detection results per chunk
    language_distribution: Dict[str, float] = field(default_factory=dict)
    
    # Total experience in months
    total_experience_months: int = 0


@dataclass
class JobDescription:
    """Structured job description after chunking.
    
    DESIGN NOTE: JD is decomposed into semantic categories so that
    skill matching, domain matching, and seniority alignment each
    operate on the most relevant JD fragment rather than the full text.
    """
    raw_text: str = ""
    title: str = ""
    must_have_skills: List[str] = field(default_factory=list)
    nice_to_have_skills: List[str] = field(default_factory=list)
    responsibilities: List[str] = field(default_factory=list)
    domain_context: str = ""
    required_experience_years: Optional[int] = None
    required_education: str = ""
    seniority_level: str = ""  # e.g., "senior", "mid", "junior"
    
    # Embedding-ready chunks
    chunks: Dict[str, str] = field(default_factory=dict)


@dataclass
class ScoreBreakdown:
    """Per-candidate score decomposition — the core of Setu's
    explainability layer.
    
    DESIGN NOTE (Uniqueness): Every sub-score is individually
    inspectable, and the final score is a pure deterministic function
    of these sub-scores + config weights. No hidden ML influence on
    the ranking — the LLM narration layer is strictly post-hoc.
    """
    skill_score: float = 0.0        # S_skill: semantic + taxonomy match
    experience_score: float = 0.0   # S_exp: recency-weighted experience
    domain_score: float = 0.0       # S_domain: domain relevance
    education_score: float = 0.0    # S_edu: degree/field alignment
    project_score: float = 0.0      # S_project: project relevance
    
    # Confidence multiplier C ∈ (0, 1]
    confidence_multiplier: float = 1.0
    
    # Final composite score
    final_score: float = 0.0
    
    # Explainability details
    matched_skills: List[str] = field(default_factory=list)
    partially_matched_skills: List[Tuple[str, str, float]] = field(
        default_factory=list
    )  # (jd_skill, resume_skill, proximity_score)
    missing_skills: List[str] = field(default_factory=list)
    top_matched: List[str] = field(default_factory=list)   # Top-3 matched
    top_gaps: List[str] = field(default_factory=list)       # Top-3 gaps
    justification: str = ""  # LLM-narrated (post-hoc only)
    
    # Informational metrics (not scoring penalties)
    tenure_stability_signal: float = 0.0  # avg tenure in months
    seniority_alignment: str = ""         # "match", "over", "under"
    career_trajectory: str = ""           # "ascending", "lateral", "mixed"


@dataclass
class CandidateResult:
    """Final output for a single candidate, ready for XLSX export."""
    resume: ParsedResume = field(default_factory=ParsedResume)
    scores: ScoreBreakdown = field(default_factory=ScoreBreakdown)
    rank: int = 0

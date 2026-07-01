# =============================================================================
# Setu — Degree Equivalence Normalizer
# =============================================================================
# Indian resumes use many variations of the same degree. This module maps
# them all to canonical equivalence classes for fair comparison.
# =============================================================================

import re
import logging
from typing import Dict

logger = logging.getLogger(__name__)

# Degree equivalence classes: {alias_lower: canonical_name}
DEGREE_ALIASES: Dict[str, str] = {
    # Engineering Bachelor's
    "b.tech": "B.Tech/B.E.", "btech": "B.Tech/B.E.", "b tech": "B.Tech/B.E.",
    "b.e.": "B.Tech/B.E.", "b.e": "B.Tech/B.E.", "be": "B.Tech/B.E.",
    "bachelor of technology": "B.Tech/B.E.",
    "bachelor of engineering": "B.Tech/B.E.",
    
    # Engineering Master's
    "m.tech": "M.Tech/M.E.", "mtech": "M.Tech/M.E.", "m tech": "M.Tech/M.E.",
    "m.e.": "M.Tech/M.E.", "m.e": "M.Tech/M.E.", "me": "M.Tech/M.E.",
    "master of technology": "M.Tech/M.E.",
    "master of engineering": "M.Tech/M.E.",
    
    # Science
    "b.sc": "B.Sc", "b.sc.": "B.Sc", "bsc": "B.Sc", "b sc": "B.Sc",
    "bachelor of science": "B.Sc",
    "m.sc": "M.Sc", "m.sc.": "M.Sc", "msc": "M.Sc", "m sc": "M.Sc",
    "master of science": "M.Sc", "ms": "M.Sc",
    
    # Business
    "mba": "MBA", "m.b.a.": "MBA", "m.b.a": "MBA",
    "master of business administration": "MBA",
    "pgdm": "PGDM", "p.g.d.m.": "PGDM",
    "post graduate diploma in management": "PGDM",
    "bba": "BBA", "b.b.a.": "BBA", "b.b.a": "BBA",
    "bachelor of business administration": "BBA",
    
    # Computer Applications
    "bca": "BCA", "b.c.a.": "BCA", "b.c.a": "BCA",
    "bachelor of computer applications": "BCA",
    "mca": "MCA", "m.c.a.": "MCA", "m.c.a": "MCA",
    "master of computer applications": "MCA",
    
    # Arts & Commerce
    "b.a.": "B.A.", "b.a": "B.A.", "ba": "B.A.", "bachelor of arts": "B.A.",
    "m.a.": "M.A.", "m.a": "M.A.", "ma": "M.A.", "master of arts": "M.A.",
    "b.com": "B.Com", "b.com.": "B.Com", "bcom": "B.Com",
    "bachelor of commerce": "B.Com",
    "m.com": "M.Com", "m.com.": "M.Com", "mcom": "M.Com",
    "master of commerce": "M.Com",
    
    # Doctorate
    "ph.d": "Ph.D", "ph.d.": "Ph.D", "phd": "Ph.D",
    "doctorate": "Ph.D", "doctor of philosophy": "Ph.D",
    
    # Diploma
    "diploma": "Diploma", "dip.": "Diploma",
    "polytechnic diploma": "Diploma", "polytechnic": "Diploma",
    
    # Other
    "12th": "12th Standard", "hsc": "12th Standard",
    "higher secondary": "12th Standard",
    "10th": "10th Standard", "ssc": "10th Standard",
    "secondary": "10th Standard",
    "iti": "ITI", "i.t.i.": "ITI",
    "industrial training institute": "ITI",
}

# Ordinal degree levels for comparison
# Higher number = higher degree
DEGREE_LEVELS: Dict[str, int] = {
    "10th Standard": 0,
    "12th Standard": 1,
    "ITI": 1,
    "Diploma": 2,
    "BCA": 3, "BBA": 3, "B.A.": 3, "B.Com": 3, "B.Sc": 3,
    "B.Tech/B.E.": 3,
    "PGDM": 4,
    "MCA": 4, "MBA": 4, "M.A.": 4, "M.Com": 4, "M.Sc": 4,
    "M.Tech/M.E.": 4,
    "Ph.D": 5,
}


def normalize_degree(degree: str) -> str:
    """Normalize a degree string to its canonical equivalence class.
    
    Args:
        degree: Raw degree string from resume (e.g., "B.Tech", "Bachelor of Technology")
        
    Returns:
        Canonical degree name (e.g., "B.Tech/B.E.")
    """
    if not degree:
        return degree
    
    cleaned = degree.strip().lower()
    
    # Remove parenthetical content like "(Computer Science)"
    cleaned_no_paren = re.sub(r'\s*\(.*?\)', '', cleaned).strip()
    
    # Direct lookup
    if cleaned_no_paren in DEGREE_ALIASES:
        return DEGREE_ALIASES[cleaned_no_paren]
    
    if cleaned in DEGREE_ALIASES:
        return DEGREE_ALIASES[cleaned]
    
    # Partial match: check if any alias is contained in the string
    for alias, canonical in DEGREE_ALIASES.items():
        if len(alias) >= 3 and alias in cleaned:
            return canonical
    
    return degree.strip()


def get_degree_level(canonical_degree: str) -> int:
    """Get the ordinal level of a canonical degree.
    
    Used for comparing education levels between candidate and JD requirement.
    
    Args:
        canonical_degree: Normalized degree name
        
    Returns:
        Ordinal level (0-5), where 0=school, 5=doctorate
    """
    return DEGREE_LEVELS.get(canonical_degree, 2)  # Default to diploma level

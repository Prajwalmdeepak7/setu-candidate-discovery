# =============================================================================
# Setu — NER-based Entity Extractor
# =============================================================================
# Extracts structured entities from parsed resume sections using spaCy
# NER + custom regex rules optimized for Indian resume phrasing.
# =============================================================================

import re
import logging
from typing import Dict, List, Optional
from src.models import (
    ParsedResume, ContactInfo, WorkExperience, Education, Project
)
from src.extraction.skill_normalizer import normalize_skills, extract_skills_from_text
from src.extraction.degree_normalizer import normalize_degree, get_degree_level
from src.extraction.date_parser import parse_date_range, calculate_duration_months

logger = logging.getLogger(__name__)

# Contact patterns
EMAIL_RE = re.compile(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}')
PHONE_RE = re.compile(
    r'(?:\+91[\s-]?)?(?:0)?(?:\d[\s-]?){10}|'
    r'(?:\+91[\s-]?)?(?:\d{5}[\s-]?\d{5})'
)
LINKEDIN_RE = re.compile(r'(?:https?://)?(?:www\.)?linkedin\.com/in/[\w-]+', re.IGNORECASE)
GITHUB_RE = re.compile(r'(?:https?://)?(?:www\.)?github\.com/[\w-]+', re.IGNORECASE)

# Job title patterns common in Indian resumes
TITLE_PATTERNS = [
    r'\b(?:Senior|Sr\.?|Junior|Jr\.?|Lead|Principal|Staff|Chief|Head)\s+'
    r'(?:Software|Frontend|Backend|Full[\s-]?Stack|DevOps|Cloud|Data|ML|AI|QA|Test|Mobile|Android|iOS|Web|Product|Business|System|Solutions|Network|Database|Security|UI/?UX)\s*'
    r'(?:Engineer|Developer|Architect|Analyst|Scientist|Manager|Designer|Consultant|Administrator|Specialist|Intern|Trainee)',
    r'\b(?:Software|Frontend|Backend|Full[\s-]?Stack|DevOps|Cloud|Data|ML|AI|QA|Test|Mobile|Android|iOS|Web)\s*'
    r'(?:Engineer|Developer|Architect|Analyst|Scientist)\b',
    r'\b(?:Product|Project|Program|Engineering|Technical|Technology)\s+'
    r'(?:Manager|Director|Lead|Head|VP|Vice President)\b',
    r'\b(?:CTO|CIO|CEO|VP Engineering|Tech Lead|Team Lead|Scrum Master)\b',
    r'\b(?:Intern|Trainee|Apprentice|Fresher)\b',
]
TITLE_RE = re.compile('|'.join(TITLE_PATTERNS), re.IGNORECASE)

# Experience entry pattern: Title | Company | Dates
EXP_ENTRY_RE = re.compile(
    r'(.+?)(?:\s*[-–—|,@at]\s*|\sat\s)(.+?)(?:\s*[-–—|,]\s*)'
    r'((?:(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\w*[\s.,\'-]*\d{2,4}|'
    r'(?:19|20)\d{2}|\d{1,2}/\d{2,4})'
    r'\s*[-–—to]+\s*'
    r'(?:(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\w*[\s.,\'-]*\d{2,4}|'
    r'(?:19|20)\d{2}|\d{1,2}/\d{2,4}|[Pp]resent|[Cc]urrent|[Tt]ill\s*[Dd]ate|[Oo]ngoing))',
    re.IGNORECASE
)


def _extract_contact(text: str) -> ContactInfo:
    """Extract contact information from contact section text."""
    contact = ContactInfo()
    
    # Email
    email_match = EMAIL_RE.search(text)
    if email_match:
        contact.email = email_match.group()
    
    # Phone
    phone_match = PHONE_RE.search(text)
    if phone_match:
        contact.phone = phone_match.group().strip()
    
    # LinkedIn
    linkedin_match = LINKEDIN_RE.search(text)
    if linkedin_match:
        contact.linkedin = linkedin_match.group()
    
    # GitHub
    github_match = GITHUB_RE.search(text)
    if github_match:
        contact.github = github_match.group()
    
    # Name: typically the first non-empty line that isn't contact info
    lines = [l.strip() for l in text.split('\n') if l.strip()]
    for line in lines:
        # Skip lines that are just contact info
        if EMAIL_RE.search(line) and len(line) < 60:
            continue
        if PHONE_RE.search(line) and len(line) < 30:
            continue
        if any(kw in line.lower() for kw in ['email', 'phone', 'mobile', 'address', 'linkedin']):
            continue
        # First remaining short line is likely the name
        if len(line) < 60 and not line.startswith(('http', 'www')):
            contact.name = line.strip('|: -–—')
            break
    
    # Location: look for city/state patterns
    location_pattern = re.compile(
        r'(?:Location|Address|City|Place)[\s:]+(.+?)(?:\n|$)|'
        r'\b((?:Bangalore|Bengaluru|Mumbai|Delhi|Hyderabad|Chennai|Pune|Kolkata|'
        r'Ahmedabad|Noida|Gurgaon|Gurugram|Kochi|Jaipur|Lucknow|Chandigarh|'
        r'Indore|Nagpur|Coimbatore|Trivandrum|Thiruvananthapuram)'
        r'(?:\s*,\s*(?:Karnataka|Maharashtra|Telangana|Tamil Nadu|Delhi NCR|'
        r'Rajasthan|Uttar Pradesh|Kerala|Gujarat|India))?)\b',
        re.IGNORECASE
    )
    loc_match = location_pattern.search(text)
    if loc_match:
        contact.location = (loc_match.group(1) or loc_match.group(2) or "").strip()
    
    return contact


def _extract_experience(text: str) -> List[WorkExperience]:
    """Extract work experience entries from experience section."""
    experiences = []
    
    if not text:
        return experiences
    
    # Split into individual experience blocks
    # Look for date ranges as block separators
    lines = text.split('\n')
    current_block = []
    blocks = []
    
    date_range_re = re.compile(
        r'(?:(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\w*[\s.,\'-]*\d{2,4}|'
        r'(?:19|20)\d{2}|\d{1,2}/\d{2,4})'
        r'\s*[-–—to]+\s*'
        r'(?:(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\w*[\s.,\'-]*\d{2,4}|'
        r'(?:19|20)\d{2}|\d{1,2}/\d{2,4}|[Pp]resent|[Cc]urrent|[Tt]ill\s*[Dd]ate|[Oo]ngoing)',
        re.IGNORECASE
    )
    
    for line in lines:
        stripped = line.strip()
        if not stripped:
            continue
        
        # Check if this line contains a date range (new block indicator)
        if date_range_re.search(stripped) and current_block:
            # Check if this date range is on a line with title/company info
            # If so, start a new block
            if len(stripped) > 10:  # Not just a bare date
                blocks.append(current_block)
                current_block = [stripped]
                continue
        
        current_block.append(stripped)
    
    if current_block:
        blocks.append(current_block)
    
    # Parse each block into a WorkExperience
    for block in blocks:
        exp = WorkExperience()
        block_text = '\n'.join(block)
        
        # Extract date range
        date_match = date_range_re.search(block_text)
        if date_match:
            date_str = date_match.group()
            start, end, is_current = parse_date_range(date_str)
            exp.start_date = start
            exp.end_date = end
            exp.is_current = is_current
            exp.duration_months = calculate_duration_months(start, end)
        
        # Extract title
        title_match = TITLE_RE.search(block_text)
        if title_match:
            exp.title = title_match.group().strip()
        
        # First line often has title and/or company
        first_line = block[0] if block else ""
        if not exp.title and first_line:
            # Take the first line as title if short enough
            parts = re.split(r'[-–—|,@]', first_line)
            if parts:
                exp.title = parts[0].strip()
                if len(parts) > 1:
                    exp.company = parts[1].strip()
        
        # Description: bullet points and descriptive text
        desc_lines = []
        for line in block[1:]:
            clean = line.strip().lstrip('•-→▪●*')
            if clean and not date_range_re.search(clean):
                desc_lines.append(clean.strip())
        exp.description = '\n'.join(desc_lines)
        
        # Extract skills mentioned in the experience
        exp.skills_used = extract_skills_from_text(block_text)
        
        if exp.title or exp.company or exp.description:
            experiences.append(exp)
    
    return experiences


def _extract_education(text: str) -> List[Education]:
    """Extract education entries from education section."""
    education_list = []
    
    if not text:
        return education_list
    
    # Split into entries (by line or paragraph)
    entries = re.split(r'\n\s*\n|\n(?=[A-Z])', text)
    if len(entries) <= 1:
        entries = text.split('\n')
    
    degree_re = re.compile(
        r'\b(B\.?Tech|B\.?E\.?|M\.?Tech|M\.?E\.?|B\.?Sc\.?|M\.?Sc\.?|'
        r'MBA|BCA|MCA|Ph\.?D|B\.?Com|B\.?A\.?|BBA|Diploma|'
        r'Bachelor\s+of\s+\w+|Master\s+of\s+\w+|Doctorate)\b',
        re.IGNORECASE
    )
    
    year_re = re.compile(r'\b(19|20)\d{2}\b')
    gpa_re = re.compile(r'(?:CGPA|GPA|CPI)\s*[:=]?\s*(\d+\.?\d*)\s*(?:/\s*(\d+))?', re.IGNORECASE)
    pct_re = re.compile(r'(?:Percentage|%|percent)\s*[:=]?\s*(\d+\.?\d*)%?', re.IGNORECASE)
    
    current_edu = Education()
    
    for entry in entries:
        entry = entry.strip()
        if not entry:
            continue
        
        # Check for degree
        deg_match = degree_re.search(entry)
        if deg_match:
            if current_edu.degree:  # Save previous
                education_list.append(current_edu)
                current_edu = Education()
            
            current_edu.degree = deg_match.group()
            current_edu.canonical_degree = normalize_degree(current_edu.degree)
            
            # Extract field of study
            fos_match = re.search(
                r'(?:in|of)\s+([A-Za-z\s&]+?)(?:\s*[-–—|,]|\s*(?:from|at)|\s*\d|\s*$)',
                entry, re.IGNORECASE
            )
            if fos_match:
                current_edu.field_of_study = fos_match.group(1).strip()
        
        # Year
        year_matches = year_re.findall(entry)
        if year_matches:
            current_edu.year = int(year_matches[-1] + year_matches[-1][-2:] 
                                   if len(year_matches[-1]) == 2 
                                   else year_matches[-1])
            # Re-parse: findall returns the group, need full match
            full_years = re.findall(r'\b((?:19|20)\d{2})\b', entry)
            if full_years:
                current_edu.year = int(full_years[-1])
        
        # GPA
        gpa_match = gpa_re.search(entry)
        if gpa_match:
            gpa_val = float(gpa_match.group(1))
            gpa_max = float(gpa_match.group(2)) if gpa_match.group(2) else 10.0
            current_edu.gpa = gpa_val / gpa_max if gpa_max > 0 else gpa_val
        
        # Percentage
        if not current_edu.gpa:
            pct_match = pct_re.search(entry)
            if pct_match:
                current_edu.gpa = float(pct_match.group(1)) / 100.0
        
        # Institution (often after "from" or after the degree)
        inst_patterns = [
            r'(?:from|at)\s+([A-Za-z\s.()]+?)(?:\s*[-–—|,]|\s*\d|\s*$)',
            r'[-–—|]\s*([A-Za-z\s.()]+?)(?:\s*[-–—|,]|\s*\d|\s*$)',
        ]
        for pattern in inst_patterns:
            inst_match = re.search(pattern, entry, re.IGNORECASE)
            if inst_match:
                inst = inst_match.group(1).strip()
                if len(inst) > 3 and not degree_re.search(inst):
                    current_edu.institution = inst
                    break
    
    if current_edu.degree:
        education_list.append(current_edu)
    
    return education_list


def _extract_projects(text: str) -> List[Project]:
    """Extract project entries from projects section."""
    projects = []
    
    if not text:
        return projects
    
    # Split into project blocks
    lines = text.split('\n')
    blocks = []
    current = []
    
    for line in lines:
        stripped = line.strip()
        if not stripped:
            if current:
                blocks.append(current)
                current = []
            continue
        
        # New project: numbered item or short title-like line
        if (re.match(r'^\d+[\.\)]\s', stripped) or
            (len(stripped) < 80 and not stripped.startswith(('-', '•', '→', '*'))
             and current)):
            if current and len(current) > 1:
                blocks.append(current)
                current = [stripped]
            else:
                current.append(stripped)
        else:
            current.append(stripped)
    
    if current:
        blocks.append(current)
    
    for block in blocks:
        proj = Project()
        if block:
            # First line is likely the title
            proj.title = block[0].lstrip('0123456789.)- ').strip()
            
            # Rest is description
            desc_lines = []
            for line in block[1:]:
                clean = line.strip().lstrip('•-→▪●*')
                desc_lines.append(clean.strip())
            proj.description = '\n'.join(desc_lines)
            
            # Extract technologies from description
            full_text = '\n'.join(block)
            tech_match = re.search(
                r'(?:Tech(?:nolog(?:y|ies))?|Stack|Tools?|Built with|Using)\s*[:=-]\s*(.+)',
                full_text, re.IGNORECASE
            )
            if tech_match:
                techs = re.split(r'[,|;]', tech_match.group(1))
                proj.technologies = [t.strip() for t in techs if t.strip()]
            else:
                proj.technologies = extract_skills_from_text(full_text)
        
        if proj.title:
            projects.append(proj)
    
    return projects


def extract_entities(parsed_sections: Dict[str, str]) -> ParsedResume:
    """Main extraction function: turn parsed sections into a structured ParsedResume.
    
    Args:
        parsed_sections: Dict from section_parser mapping section names to text
        
    Returns:
        Populated ParsedResume dataclass
    """
    resume = ParsedResume()
    resume.section_texts = {k: v for k, v in parsed_sections.items() 
                           if k != 'full_text'}
    resume.raw_text = parsed_sections.get('full_text', '')
    
    # 1. Contact
    contact_text = parsed_sections.get('contact', '')
    if not contact_text:
        contact_text = resume.raw_text[:500]  # Check first 500 chars
    resume.contact = _extract_contact(contact_text)
    
    # 2. Summary
    resume.summary = parsed_sections.get('summary', '')
    
    # 3. Skills
    skills_text = parsed_sections.get('skills', '')
    if skills_text:
        resume.skills = extract_skills_from_text(skills_text)
        resume.normalized_skills = normalize_skills(resume.skills)
    
    # 4. Experience
    exp_text = parsed_sections.get('experience', '')
    resume.experience = _extract_experience(exp_text)
    
    # Calculate total experience
    total_months = 0
    for exp in resume.experience:
        total_months += exp.duration_months
    resume.total_experience_months = total_months
    
    # Also extract skills mentioned in experience
    for exp in resume.experience:
        for skill in exp.skills_used:
            if skill not in resume.skills:
                resume.skills.append(skill)
    resume.normalized_skills = normalize_skills(resume.skills)
    
    # 5. Education
    edu_text = parsed_sections.get('education', '')
    resume.education = _extract_education(edu_text)
    
    # 6. Certifications
    cert_text = parsed_sections.get('certifications', '')
    if cert_text:
        resume.certifications = [
            line.strip().lstrip('•-→▪●*').strip()
            for line in cert_text.split('\n')
            if line.strip() and len(line.strip()) > 3
        ]
    
    # 7. Projects
    proj_text = parsed_sections.get('projects', '')
    resume.projects = _extract_projects(proj_text)
    
    # Compute section-level confidence
    for section_name in ['contact', 'skills', 'experience', 'education']:
        text = parsed_sections.get(section_name, '')
        if text and len(text.strip()) > 20:
            resume.section_confidence[section_name] = 0.9
        elif text:
            resume.section_confidence[section_name] = 0.5
        else:
            resume.section_confidence[section_name] = 0.1
    
    # Boost contact confidence if we found email
    if resume.contact.email:
        resume.section_confidence['contact'] = 1.0
    
    logger.info(
        f"Extracted: {resume.contact.name} | "
        f"{len(resume.skills)} skills | "
        f"{len(resume.experience)} exp entries | "
        f"{len(resume.education)} edu entries | "
        f"{len(resume.projects)} projects"
    )
    
    return resume

# =============================================================================
# Setu — End-to-End Pipeline Orchestrator
# =============================================================================
# Connects all modules into a single pipeline:
# Ingestion → Parsing → Extraction → Language → Scoring → Export
#
# This is the heart that ties Setu together. It processes resumes
# sequentially (or in parallel with ThreadPoolExecutor), scores them
# against a JD, and produces the ranked XLSX output.
# =============================================================================

import os
import re
import logging
import datetime
from typing import Dict, List, Optional, Tuple

from src.models import (
    ParsedResume, JobDescription, ScoreBreakdown, CandidateResult
)
from src.ingestion.loader import load_resume, load_resumes_from_directory
from src.parsing.section_parser import parse_sections
from src.extraction.ner_extractor import extract_entities
from src.extraction.skill_normalizer import normalize_skills
from src.language.detector import detect_languages_per_chunk
from src.taxonomy.skill_graph import build_skill_graph
from src.embeddings.encoder import SetuEncoder
from src.scoring.scoring_engine import compute_final_score, load_weights
from src.explainability.breakdown import generate_justification
from src.explainability.narrator import generate_llm_justification
from src.export.xlsx_exporter import export_to_xlsx

logger = logging.getLogger(__name__)


def parse_job_description(jd_text: str) -> JobDescription:
    """Parse a job description into structured chunks.
    
    Extracts must-have skills, nice-to-have skills, responsibilities,
    domain context, experience requirement, education requirement,
    and seniority level from free-form JD text.
    
    Args:
        jd_text: Raw job description text
        
    Returns:
        Structured JobDescription
    """
    jd = JobDescription(raw_text=jd_text)
    
    lines = jd_text.split('\n')
    current_section = None
    section_texts: Dict[str, List[str]] = {
        'must_have': [], 'nice_to_have': [], 'responsibilities': [],
        'domain': [], 'education': [], 'title': [],
    }
    
    for line in lines:
        stripped = line.strip()
        if not stripped:
            continue
        
        stripped_lower = stripped.lower()
        
        # Detect section headers
        if any(kw in stripped_lower for kw in ['must-have', 'must have', 'required skills', 'requirements']):
            current_section = 'must_have'
            continue
        elif any(kw in stripped_lower for kw in ['nice-to-have', 'nice to have', 'preferred', 'good to have', 'bonus']):
            current_section = 'nice_to_have'
            continue
        elif any(kw in stripped_lower for kw in ['responsibilities', 'duties', 'what you will do', 'role']):
            current_section = 'responsibilities'
            continue
        elif any(kw in stripped_lower for kw in ['domain', 'about the', 'company', 'industry']):
            current_section = 'domain'
            continue
        elif any(kw in stripped_lower for kw in ['education', 'qualification', 'degree']):
            current_section = 'education'
            continue
        elif any(kw in stripped_lower for kw in ['experience:', 'experience required']):
            # Extract years
            year_match = re.search(r'(\d+)\s*[-–+]\s*(\d+)?\s*years?', stripped, re.IGNORECASE)
            if year_match:
                jd.required_experience_years = int(year_match.group(1))
            continue
        
        # Detect title (typically first line or after "Role:" etc.)
        if not jd.title and len(stripped) < 60:
            if any(kw in stripped_lower for kw in ['developer', 'engineer', 'manager', 'analyst', 'designer', 'architect']):
                jd.title = stripped
                # Infer seniority from title
                if 'senior' in stripped_lower or 'sr' in stripped_lower:
                    jd.seniority_level = 'senior'
                elif 'lead' in stripped_lower or 'principal' in stripped_lower:
                    jd.seniority_level = 'lead'
                elif 'junior' in stripped_lower or 'jr' in stripped_lower:
                    jd.seniority_level = 'junior'
                else:
                    jd.seniority_level = 'mid'
                continue
        
        # Experience line
        exp_match = re.search(r'(?:Experience|Exp)\s*[:=]\s*(\d+)\s*[-–+]\s*(\d+)?\s*years?', stripped, re.IGNORECASE)
        if exp_match:
            jd.required_experience_years = int(exp_match.group(1))
            continue
        
        # Add to current section
        if current_section:
            # Clean bullet point markers
            clean = stripped.lstrip('•-→▪●*').strip()
            if clean:
                section_texts[current_section].append(clean)
    
    # Build structured fields
    from src.extraction.skill_normalizer import normalize_skill
    
    jd.must_have_skills = [
        normalize_skill(s) for s in section_texts['must_have'] if len(s) < 60
    ]
    jd.nice_to_have_skills = [
        normalize_skill(s) for s in section_texts['nice_to_have'] if len(s) < 60
    ]
    jd.responsibilities = section_texts['responsibilities']
    jd.domain_context = ' '.join(section_texts['domain'])
    
    if section_texts['education']:
        jd.required_education = ' '.join(section_texts['education'])
    
    # Build chunks for embedding
    jd.chunks = {
        'must_have_skills': ', '.join(jd.must_have_skills),
        'nice_to_have_skills': ', '.join(jd.nice_to_have_skills),
        'responsibilities': ' '.join(jd.responsibilities),
        'domain_context': jd.domain_context,
    }
    
    # If no structured extraction worked, try to extract skills from full text
    if not jd.must_have_skills:
        from src.extraction.skill_normalizer import extract_skills_from_text
        all_skills = extract_skills_from_text(jd_text)
        # Split roughly: first 60% must-have, rest nice-to-have
        split = max(1, int(len(all_skills) * 0.6))
        jd.must_have_skills = all_skills[:split]
        jd.nice_to_have_skills = all_skills[split:]
    
    if not jd.seniority_level:
        jd.seniority_level = 'mid'
    
    if not jd.required_experience_years:
        jd.required_experience_years = 3
    
    logger.info(
        f"Parsed JD: {jd.title} | "
        f"Must-have: {len(jd.must_have_skills)} skills | "
        f"Nice-to-have: {len(jd.nice_to_have_skills)} | "
        f"Seniority: {jd.seniority_level} | "
        f"Exp: {jd.required_experience_years}+ years"
    )
    
    return jd


def process_single_resume(
    file_path: str,
    text: str,
    parse_confidence: float,
    jd: JobDescription,
    skill_graph: Dict,
    encoder: SetuEncoder,
    config_path: str = None,
) -> CandidateResult:
    """Process a single resume through the full pipeline.
    
    Args:
        file_path: Path to the resume file
        text: Extracted resume text
        parse_confidence: Text extraction confidence
        jd: Structured job description
        skill_graph: Skill proximity graph
        encoder: Embedding encoder
        config_path: Path to scoring config
        
    Returns:
        CandidateResult with scores and metadata
    """
    result = CandidateResult()
    
    try:
        # Step 1: Parse sections
        sections = parse_sections(text)
        
        # Step 2: Extract entities
        resume = extract_entities(sections)
        resume.file_path = file_path
        resume.parse_confidence = parse_confidence
        
        # Step 3: Language detection
        resume.language_distribution = detect_languages_per_chunk(text)
        
        # Step 4: Score against JD
        scores = compute_final_score(
            candidate=resume,
            jd=jd,
            config_path=config_path,
            skill_graph=skill_graph,
            encoder=encoder,
        )
        
        # Step 5: Generate justification
        # Template-based (deterministic) — LLM narration is optional
        scores.justification = generate_justification(scores, resume.contact.name)
        
        result.resume = resume
        result.scores = scores
        
    except Exception as e:
        logger.error(f"Failed to process {file_path}: {e}", exc_info=True)
        result.resume = ParsedResume(file_path=file_path)
        result.scores = ScoreBreakdown(final_score=0.0, justification=f"Processing error: {e}")
    
    return result


def run_pipeline(
    resume_dir: str = None,
    resume_files: List[str] = None,
    jd_text: str = None,
    jd_file: str = None,
    output_path: str = 'outputs/ranked_candidates.xlsx',
    config_path: str = None,
    lightweight: bool = True,
    use_llm: bool = False,
) -> Tuple[List[CandidateResult], Dict]:
    """Run the complete Setu pipeline end-to-end.
    
    Args:
        resume_dir: Directory containing resume files
        resume_files: Explicit list of resume file paths
        jd_text: Job description text (direct)
        jd_file: Path to JD text file
        output_path: Output XLSX path
        config_path: Path to scoring config
        lightweight: Use lightweight mode (TF-IDF instead of neural models)
        use_llm: Enable LLM narration (requires ANTHROPIC_API_KEY)
        
    Returns:
        Tuple of (ranked_results, pipeline_stats)
    """
    start_time = datetime.datetime.now()
    stats = {
        'start_time': start_time.isoformat(),
        'resumes_processed': 0,
        'resumes_failed': 0,
        'parse_confidences': [],
        'errors': [],
    }
    
    logger.info("=" * 60)
    logger.info("SETU PIPELINE — Starting")
    logger.info("=" * 60)
    
    # --- Load JD ---
    if jd_text is None and jd_file:
        with open(jd_file, 'r', encoding='utf-8') as f:
            jd_text = f.read()
    
    if jd_text is None:
        # Use sample JD
        from data.sample_data import get_sample_job_description
        jd_text = get_sample_job_description()
        logger.info("Using sample job description")
    
    jd = parse_job_description(jd_text)
    
    # --- Initialize models ---
    logger.info(f"Initializing encoder (lightweight={lightweight})")
    encoder = SetuEncoder(lightweight=lightweight)
    
    # Build skill graph
    all_skills = jd.must_have_skills + jd.nice_to_have_skills
    skill_graph = build_skill_graph(all_skills, lightweight=lightweight)
    
    # --- Load resumes ---
    resume_data: List[Tuple[str, str, float]] = []
    
    if resume_dir:
        resume_data = load_resumes_from_directory(resume_dir)
    elif resume_files:
        for fp in resume_files:
            try:
                text, conf = load_resume(fp)
                resume_data.append((fp, text, conf))
            except Exception as e:
                logger.error(f"Failed to load {fp}: {e}")
                stats['errors'].append(f"Load failed: {fp}: {e}")
    
    if not resume_data:
        # Use sample data
        from data.sample_data import get_sample_resumes
        logger.info("Using sample resume data for demo")
        samples = get_sample_resumes()
        for sample in samples:
            resume_data.append((
                sample['filename'],
                sample['content'],
                0.95  # High confidence for clean text
            ))
    
    logger.info(f"Processing {len(resume_data)} resumes")
    
    # --- Fit encoder on corpus ---
    corpus_texts = [text for _, text, _ in resume_data] + [jd_text]
    encoder.fit_corpus(corpus_texts)
    
    # --- Process each resume ---
    results: List[CandidateResult] = []
    
    for file_path, text, parse_confidence in resume_data:
        logger.info(f"Processing: {os.path.basename(file_path)}")
        
        result = process_single_resume(
            file_path=file_path,
            text=text,
            parse_confidence=parse_confidence,
            jd=jd,
            skill_graph=skill_graph,
            encoder=encoder,
            config_path=config_path,
        )
        
        results.append(result)
        stats['resumes_processed'] += 1
        stats['parse_confidences'].append(parse_confidence)
        
        if result.scores.final_score == 0.0 and 'error' in (result.scores.justification or '').lower():
            stats['resumes_failed'] += 1
    
    # --- Rank candidates ---
    results.sort(key=lambda r: r.scores.final_score, reverse=True)
    for i, result in enumerate(results, 1):
        result.rank = i
    
    # --- Optional LLM narration ---
    if use_llm:
        for result in results:
            try:
                result.scores.justification = generate_llm_justification(
                    result.scores, result.resume.contact.name
                )
            except Exception as e:
                logger.warning(f"LLM narration failed for {result.resume.contact.name}: {e}")
    
    # --- Export ---
    output_abs = export_to_xlsx(results, output_path)
    
    # --- Stats ---
    end_time = datetime.datetime.now()
    duration = (end_time - start_time).total_seconds()
    
    stats['end_time'] = end_time.isoformat()
    stats['duration_seconds'] = round(duration, 2)
    stats['output_file'] = output_abs
    stats['top_candidate'] = results[0].resume.contact.name if results else "N/A"
    stats['top_score'] = results[0].scores.final_score if results else 0.0
    
    logger.info("=" * 60)
    logger.info(f"SETU PIPELINE — Complete in {duration:.1f}s")
    logger.info(f"  Processed: {stats['resumes_processed']} resumes")
    logger.info(f"  Failed: {stats['resumes_failed']}")
    logger.info(f"  Top candidate: {stats['top_candidate']} ({stats['top_score']:.4f})")
    logger.info(f"  Output: {output_abs}")
    logger.info("=" * 60)
    
    return results, stats


def save_pipeline_log(stats: Dict, log_path: str = 'outputs/pipeline_run_log.txt'):
    """Save pipeline run statistics to a log file.
    
    Args:
        stats: Pipeline statistics dict from run_pipeline
        log_path: Output log file path
    """
    os.makedirs(os.path.dirname(log_path) or '.', exist_ok=True)
    
    with open(log_path, 'w', encoding='utf-8') as f:
        f.write("=" * 60 + "\n")
        f.write("SETU PIPELINE RUN LOG\n")
        f.write("=" * 60 + "\n\n")
        
        f.write(f"Start Time:    {stats.get('start_time', 'N/A')}\n")
        f.write(f"End Time:      {stats.get('end_time', 'N/A')}\n")
        f.write(f"Duration:      {stats.get('duration_seconds', 0):.2f} seconds\n\n")
        
        f.write(f"Resumes Processed: {stats.get('resumes_processed', 0)}\n")
        f.write(f"Resumes Failed:    {stats.get('resumes_failed', 0)}\n\n")
        
        confidences = stats.get('parse_confidences', [])
        if confidences:
            f.write("Parse Confidence Distribution:\n")
            f.write(f"  Min:    {min(confidences):.3f}\n")
            f.write(f"  Max:    {max(confidences):.3f}\n")
            f.write(f"  Mean:   {sum(confidences)/len(confidences):.3f}\n")
            f.write(f"  Median: {sorted(confidences)[len(confidences)//2]:.3f}\n\n")
        
        f.write(f"Top Candidate: {stats.get('top_candidate', 'N/A')}\n")
        f.write(f"Top Score:     {stats.get('top_score', 0):.4f}\n\n")
        
        f.write(f"Output File: {stats.get('output_file', 'N/A')}\n\n")
        
        errors = stats.get('errors', [])
        if errors:
            f.write("Errors:\n")
            for err in errors:
                f.write(f"  - {err}\n")
        else:
            f.write("Errors: None\n")
        
        f.write("\n" + "=" * 60 + "\n")
    
    logger.info(f"Pipeline log saved: {log_path}")

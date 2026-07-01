# =============================================================================
# Setu — Unit Tests
# =============================================================================
# Tests cover: header-alias resolution, skill normalization, date parsing,
# degree normalization, scoring determinism, and XLSX export structure.
# =============================================================================

import os
import sys
import datetime
import pytest

# Add project root to path
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT_ROOT)


# =============================================================================
# Test: Section Parser / Header-Alias Resolution
# =============================================================================
class TestSectionParser:
    """Tests for fuzzy header-alias resolution."""
    
    def test_exact_match_skills(self):
        from src.parsing.section_parser import _fuzzy_match_header
        section, score = _fuzzy_match_header("Technical Skills")
        assert section == "skills"
        assert score >= 70
    
    def test_fuzzy_match_skills_variation(self):
        from src.parsing.section_parser import _fuzzy_match_header
        section, _ = _fuzzy_match_header("Technical Proficiencies")
        assert section == "skills"
    
    def test_fuzzy_match_experience(self):
        from src.parsing.section_parser import _fuzzy_match_header
        section, _ = _fuzzy_match_header("Work Experience")
        assert section == "experience"
    
    def test_fuzzy_match_education(self):
        from src.parsing.section_parser import _fuzzy_match_header
        section, _ = _fuzzy_match_header("Educational Qualifications")
        assert section == "education"
    
    def test_fuzzy_match_projects(self):
        from src.parsing.section_parser import _fuzzy_match_header
        section, _ = _fuzzy_match_header("Academic Projects")
        assert section == "projects"
    
    def test_fuzzy_match_indian_headers(self):
        from src.parsing.section_parser import _fuzzy_match_header
        section, _ = _fuzzy_match_header("Areas of Expertise")
        assert section == "skills"
    
    def test_fuzzy_match_contact(self):
        from src.parsing.section_parser import _fuzzy_match_header
        section, _ = _fuzzy_match_header("Personal Details")
        assert section == "contact"
    
    def test_parse_sections_basic(self):
        from src.parsing.section_parser import parse_sections
        text = """JOHN DOE
john@email.com

TECHNICAL SKILLS
Python, Java, React

WORK EXPERIENCE
Software Engineer at TCS
2020 - Present

EDUCATION
B.Tech in CS from IIT Delhi - 2020
"""
        sections = parse_sections(text)
        assert "skills" in sections
        assert "experience" in sections
        assert "education" in sections


# =============================================================================
# Test: Skill Normalization
# =============================================================================
class TestSkillNormalizer:
    """Tests for skill alias normalization."""
    
    def test_react_aliases(self):
        from src.extraction.skill_normalizer import normalize_skill
        assert normalize_skill("ReactJS") == "React"
        assert normalize_skill("React.js") == "React"
        assert normalize_skill("react") == "React"
    
    def test_nodejs_aliases(self):
        from src.extraction.skill_normalizer import normalize_skill
        assert normalize_skill("Node.js") == "Node.js"
        assert normalize_skill("nodejs") == "Node.js"
    
    def test_python_aliases(self):
        from src.extraction.skill_normalizer import normalize_skill
        assert normalize_skill("Python3") == "Python"
        assert normalize_skill("python") == "Python"
    
    def test_aws_aliases(self):
        from src.extraction.skill_normalizer import normalize_skill
        assert normalize_skill("Amazon Web Services") == "AWS"
        assert normalize_skill("aws") == "AWS"
    
    def test_ml_aliases(self):
        from src.extraction.skill_normalizer import normalize_skill
        assert normalize_skill("Machine Learning") == "Machine Learning"
        assert normalize_skill("ML") == "Machine Learning"
    
    def test_kubernetes_aliases(self):
        from src.extraction.skill_normalizer import normalize_skill
        assert normalize_skill("K8s") == "Kubernetes"
        assert normalize_skill("kubernetes") == "Kubernetes"
    
    def test_normalize_skills_dedup(self):
        from src.extraction.skill_normalizer import normalize_skills
        result = normalize_skills(["ReactJS", "React.js", "react", "Python"])
        assert len(result) == 2  # React + Python
        assert "React" in result
        assert "Python" in result
    
    def test_unknown_skill_passthrough(self):
        from src.extraction.skill_normalizer import normalize_skill
        result = normalize_skill("SomeObscureFramework")
        assert result == "SomeObscureFramework"


# =============================================================================
# Test: Degree Normalization
# =============================================================================
class TestDegreeNormalizer:
    """Tests for degree equivalence normalization."""
    
    def test_btech_aliases(self):
        from src.extraction.degree_normalizer import normalize_degree
        assert normalize_degree("B.Tech") == "B.Tech/B.E."
        assert normalize_degree("B.E.") == "B.Tech/B.E."
        assert normalize_degree("Bachelor of Technology") == "B.Tech/B.E."
        assert normalize_degree("Bachelor of Engineering") == "B.Tech/B.E."
    
    def test_mtech_aliases(self):
        from src.extraction.degree_normalizer import normalize_degree
        assert normalize_degree("M.Tech") == "M.Tech/M.E."
        assert normalize_degree("Master of Technology") == "M.Tech/M.E."
    
    def test_mba(self):
        from src.extraction.degree_normalizer import normalize_degree
        assert normalize_degree("MBA") == "MBA"
        assert normalize_degree("M.B.A.") == "MBA"
    
    def test_phd(self):
        from src.extraction.degree_normalizer import normalize_degree
        assert normalize_degree("Ph.D") == "Ph.D"
        assert normalize_degree("PhD") == "Ph.D"
    
    def test_degree_levels(self):
        from src.extraction.degree_normalizer import get_degree_level
        assert get_degree_level("Diploma") < get_degree_level("B.Tech/B.E.")
        assert get_degree_level("B.Tech/B.E.") < get_degree_level("M.Tech/M.E.")
        assert get_degree_level("M.Tech/M.E.") < get_degree_level("Ph.D")


# =============================================================================
# Test: Date Parsing
# =============================================================================
class TestDateParser:
    """Tests for robust date parsing of Indian resume formats."""
    
    def test_dd_mm_yyyy(self):
        from src.extraction.date_parser import parse_date
        d = parse_date("15/06/2020")
        assert d is not None
        assert d.year == 2020
        assert d.month == 6
    
    def test_mon_yyyy(self):
        from src.extraction.date_parser import parse_date
        d = parse_date("Jan 2020")
        assert d is not None
        assert d.year == 2020
        assert d.month == 1
    
    def test_mon_yy(self):
        from src.extraction.date_parser import parse_date
        d = parse_date("Jan'20")
        assert d is not None
        assert d.year == 2020
    
    def test_bare_year(self):
        from src.extraction.date_parser import parse_date
        d = parse_date("2019")
        assert d is not None
        assert d.year == 2019
    
    def test_present(self):
        from src.extraction.date_parser import parse_date
        assert parse_date("Present") is None
        assert parse_date("Till Date") is None
        assert parse_date("Current") is None
        assert parse_date("Ongoing") is None
    
    def test_date_range_with_present(self):
        from src.extraction.date_parser import parse_date_range
        start, end, is_current = parse_date_range("Jun 2022 - Present")
        assert start is not None
        assert start.year == 2022
        assert is_current is True
    
    def test_date_range_year_to_year(self):
        from src.extraction.date_parser import parse_date_range
        start, end, is_current = parse_date_range("2019 - 2021")
        assert start is not None
        assert end is not None
        assert start.year == 2019
        assert end.year == 2021
    
    def test_date_range_till_date(self):
        from src.extraction.date_parser import parse_date_range
        start, end, is_current = parse_date_range("Jan 2020 - Till Date")
        assert start is not None
        assert is_current is True
    
    def test_calculate_duration(self):
        from src.extraction.date_parser import calculate_duration_months
        start = datetime.date(2020, 1, 1)
        end = datetime.date(2022, 6, 1)
        months = calculate_duration_months(start, end)
        assert months == 29  # 2 years 5 months


# =============================================================================
# Test: Scoring Determinism
# =============================================================================
class TestScoringDeterminism:
    """Tests that the scoring engine is fully deterministic.
    
    CRITICAL: This test runs the scoring function TWICE on identical
    inputs and asserts the outputs are EXACTLY identical. This is the
    core reproducibility guarantee of the Setu system.
    """
    
    def _create_test_resume(self):
        from src.models import ParsedResume, ContactInfo, WorkExperience, Education, Project
        
        resume = ParsedResume()
        resume.contact = ContactInfo(name="Test User", email="test@test.com")
        resume.normalized_skills = ["React", "Node.js", "Python", "PostgreSQL", "Docker"]
        resume.experience = [
            WorkExperience(
                title="Senior Software Engineer",
                company="TestCo",
                start_date=datetime.date(2021, 1, 1),
                end_date=None,
                is_current=True,
                duration_months=42,
                description="Built web apps with React and Node.js",
                skills_used=["React", "Node.js"]
            ),
        ]
        resume.education = [
            Education(
                degree="B.Tech",
                canonical_degree="B.Tech/B.E.",
                institution="IIT Delhi",
                year=2020,
                field_of_study="Computer Science"
            ),
        ]
        resume.projects = [
            Project(
                title="E-Commerce App",
                description="Full-stack app with React and Node.js",
                technologies=["React", "Node.js", "MongoDB"]
            ),
        ]
        resume.section_confidence = {
            'contact': 1.0, 'skills': 0.9,
            'experience': 0.9, 'education': 0.8,
        }
        resume.total_experience_months = 42
        return resume
    
    def _create_test_jd(self):
        from src.models import JobDescription
        return JobDescription(
            raw_text="Senior Developer Role",
            title="Senior Full-Stack Developer",
            must_have_skills=["React", "Node.js", "PostgreSQL"],
            nice_to_have_skills=["Docker", "TypeScript", "AWS"],
            responsibilities=["Build web apps", "Lead team"],
            domain_context="SaaS platform for HR tech",
            required_experience_years=4,
            required_education="B.Tech",
            seniority_level="senior",
        )
    
    def test_scoring_determinism(self):
        """Run scoring twice on identical inputs, assert identical output."""
        from src.scoring.scoring_engine import compute_final_score
        from src.taxonomy.skill_graph import build_skill_graph
        
        resume = self._create_test_resume()
        jd = self._create_test_jd()
        skill_graph = build_skill_graph([], lightweight=True)
        
        # Run 1
        score1 = compute_final_score(resume, jd, skill_graph=skill_graph)
        
        # Run 2 (identical inputs)
        score2 = compute_final_score(resume, jd, skill_graph=skill_graph)
        
        # Assert EXACT equality (determinism guarantee)
        assert score1.final_score == score2.final_score, \
            f"Determinism violated: {score1.final_score} != {score2.final_score}"
        assert score1.skill_score == score2.skill_score
        assert score1.experience_score == score2.experience_score
        assert score1.domain_score == score2.domain_score
        assert score1.education_score == score2.education_score
        assert score1.project_score == score2.project_score
        assert score1.confidence_multiplier == score2.confidence_multiplier
        assert score1.matched_skills == score2.matched_skills
        assert score1.missing_skills == score2.missing_skills
    
    def test_score_in_valid_range(self):
        """All scores must be in [0, 1]."""
        from src.scoring.scoring_engine import compute_final_score
        from src.taxonomy.skill_graph import build_skill_graph
        
        resume = self._create_test_resume()
        jd = self._create_test_jd()
        skill_graph = build_skill_graph([], lightweight=True)
        
        scores = compute_final_score(resume, jd, skill_graph=skill_graph)
        
        assert 0 <= scores.final_score <= 1
        assert 0 <= scores.skill_score <= 1
        assert 0 <= scores.experience_score <= 1
        assert 0 <= scores.domain_score <= 1
        assert 0 <= scores.education_score <= 1
        assert 0 <= scores.project_score <= 1
        assert 0 < scores.confidence_multiplier <= 1


# =============================================================================
# Test: XLSX Export Structure
# =============================================================================
class TestXlsxExport:
    """Tests for XLSX export structure and formatting."""
    
    def test_export_creates_file(self, tmp_path):
        from src.models import CandidateResult, ParsedResume, ScoreBreakdown, ContactInfo
        from src.export.xlsx_exporter import export_to_xlsx
        
        results = [
            CandidateResult(
                resume=ParsedResume(
                    contact=ContactInfo(name="Alice", email="alice@test.com")
                ),
                scores=ScoreBreakdown(
                    final_score=0.85, skill_score=0.9, experience_score=0.8,
                    domain_score=0.7, education_score=0.9, project_score=0.6,
                    confidence_multiplier=0.95,
                    matched_skills=["Python", "React"],
                    missing_skills=["Go"],
                    justification="Strong fit",
                ),
                rank=1,
            ),
        ]
        
        output = str(tmp_path / "test_output.xlsx")
        result_path = export_to_xlsx(results, output)
        
        assert os.path.exists(result_path)
    
    def test_export_has_correct_headers(self, tmp_path):
        from src.models import CandidateResult, ParsedResume, ScoreBreakdown, ContactInfo
        from src.export.xlsx_exporter import export_to_xlsx
        from openpyxl import load_workbook
        
        results = [
            CandidateResult(
                resume=ParsedResume(
                    contact=ContactInfo(name="Bob", email="bob@test.com")
                ),
                scores=ScoreBreakdown(final_score=0.7),
                rank=1,
            ),
        ]
        
        output = str(tmp_path / "test_headers.xlsx")
        export_to_xlsx(results, output)
        
        wb = load_workbook(output)
        ws = wb.active
        
        headers = [ws.cell(row=1, column=i).value for i in range(1, 17)]
        
        assert "Rank" in headers
        assert "Name" in headers
        assert "Final Score" in headers
        assert "Skill Score" in headers
        assert "Justification" in headers
    
    def test_export_frozen_header(self, tmp_path):
        from src.models import CandidateResult, ParsedResume, ScoreBreakdown, ContactInfo
        from src.export.xlsx_exporter import export_to_xlsx
        from openpyxl import load_workbook
        
        results = [
            CandidateResult(
                resume=ParsedResume(
                    contact=ContactInfo(name="Charlie", email="c@test.com")
                ),
                scores=ScoreBreakdown(final_score=0.6),
                rank=1,
            ),
        ]
        
        output = str(tmp_path / "test_frozen.xlsx")
        export_to_xlsx(results, output)
        
        wb = load_workbook(output)
        ws = wb.active
        
        assert ws.freeze_panes == "A2"


# =============================================================================
# Test: Experience Weighting
# =============================================================================
class TestExperienceWeighting:
    """Tests for recency decay and seniority alignment."""
    
    def test_recency_current(self):
        from src.scoring.experience_weighting import compute_recency_weight
        weight = compute_recency_weight(None)  # Current
        assert weight == 1.0
    
    def test_recency_decay(self):
        from src.scoring.experience_weighting import compute_recency_weight
        old_date = datetime.date(2015, 1, 1)
        weight = compute_recency_weight(old_date)
        assert weight < 1.0
        assert weight >= 0.1  # min_weight
    
    def test_seniority_match(self):
        from src.scoring.experience_weighting import compute_seniority_alignment
        result = compute_seniority_alignment(
            ["Senior Software Engineer"], "senior"
        )
        assert result == "match"
    
    def test_career_trajectory(self):
        from src.scoring.experience_weighting import compute_career_trajectory
        from src.models import WorkExperience
        
        exps = [
            WorkExperience(title="Senior Engineer"),  # Most recent
            WorkExperience(title="Software Engineer"),
            WorkExperience(title="Junior Developer"),
        ]
        trajectory = compute_career_trajectory(exps)
        assert trajectory == "ascending"


# =============================================================================
# Test: Skill Graph
# =============================================================================
class TestSkillGraph:
    """Tests for skill proximity graph."""
    
    def test_exact_match(self):
        from src.taxonomy.skill_graph import get_skill_proximity, build_skill_graph
        graph = build_skill_graph([], lightweight=True)
        score = get_skill_proximity("React", "React", graph)
        assert score == 1.0
    
    def test_related_skills(self):
        from src.taxonomy.skill_graph import get_skill_proximity, build_skill_graph
        graph = build_skill_graph([], lightweight=True)
        score = get_skill_proximity("React", "Next.js", graph)
        assert score > 0.5
    
    def test_unrelated_skills(self):
        from src.taxonomy.skill_graph import get_skill_proximity, build_skill_graph
        graph = build_skill_graph([], lightweight=True)
        score = get_skill_proximity("React", "SomeUnknownSkill", graph)
        assert score == 0.0


if __name__ == '__main__':
    pytest.main([__file__, '-v'])

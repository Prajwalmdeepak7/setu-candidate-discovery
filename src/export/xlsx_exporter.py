# =============================================================================
# Setu — Formatted XLSX Exporter
# =============================================================================
# Produces a polished, professional spreadsheet with:
# - Conditional formatting (green/amber/red tiers)
# - Frozen header row, autofilter, wrapped text
# - Column-by-column score breakdown for full transparency
# =============================================================================

import logging
from typing import List

from src.models import CandidateResult

logger = logging.getLogger(__name__)

# Color constants
COLOR_GREEN = "27AE60"
COLOR_AMBER = "F39C12"
COLOR_RED = "E74C3C"
COLOR_HEADER_BG = "2C3E50"
COLOR_HEADER_FG = "FFFFFF"
COLOR_ALT_ROW = "F8F9FA"


def export_to_xlsx(
    results: List[CandidateResult],
    output_path: str = 'outputs/ranked_candidates.xlsx'
) -> str:
    """Generate formatted XLSX with ranked candidates.
    
    Columns: Rank, Name, Email, Final Score, Skill Score, Experience Score,
    Domain Score, Education Score, Project Score, Confidence Multiplier,
    Matched Skills, Missing Skills, Partial Matches, Justification
    
    Formatting:
    - Score cells: green ≥0.75, amber 0.5–0.75, red <0.5
    - Frozen header row with dark background
    - Autofilter on all columns
    - Wrapped text for skill lists
    
    Args:
        results: List of CandidateResult, should be pre-sorted by score
        output_path: Output file path
        
    Returns:
        Absolute path to the generated file
    """
    import os
    
    try:
        from openpyxl import Workbook
        from openpyxl.styles import (
            PatternFill, Font, Alignment, Border, Side, numbers
        )
        from openpyxl.utils import get_column_letter
    except ImportError:
        logger.error("openpyxl not installed. Install with: pip install openpyxl")
        raise
    
    wb = Workbook()
    ws = wb.active
    ws.title = "Ranked Candidates"
    
    # --- Define styles ---
    header_fill = PatternFill(start_color=COLOR_HEADER_BG, 
                              end_color=COLOR_HEADER_BG, fill_type="solid")
    header_font = Font(name="Calibri", bold=True, color=COLOR_HEADER_FG, size=11)
    header_align = Alignment(horizontal="center", vertical="center", wrap_text=True)
    
    green_fill = PatternFill(start_color=COLOR_GREEN, end_color=COLOR_GREEN, fill_type="solid")
    amber_fill = PatternFill(start_color=COLOR_AMBER, end_color=COLOR_AMBER, fill_type="solid")
    red_fill = PatternFill(start_color=COLOR_RED, end_color=COLOR_RED, fill_type="solid")
    
    alt_fill = PatternFill(start_color=COLOR_ALT_ROW, end_color=COLOR_ALT_ROW, fill_type="solid")
    
    body_font = Font(name="Calibri", size=10)
    wrap_align = Alignment(vertical="top", wrap_text=True)
    center_align = Alignment(horizontal="center", vertical="top")
    
    thin_border = Border(
        left=Side(style='thin', color='D5D8DC'),
        right=Side(style='thin', color='D5D8DC'),
        top=Side(style='thin', color='D5D8DC'),
        bottom=Side(style='thin', color='D5D8DC'),
    )
    
    # --- Headers ---
    headers = [
        "Rank", "Name", "Email", "Final Score",
        "Skill Score", "Experience Score", "Domain Score",
        "Education Score", "Project Score", "Confidence (C)",
        "Matched Skills", "Missing Skills", "Partial Matches",
        "Seniority Fit", "Career Trajectory", "Justification"
    ]
    
    for col_idx, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col_idx, value=header)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = header_align
        cell.border = thin_border
    
    # --- Column widths ---
    col_widths = {
        1: 6,    # Rank
        2: 22,   # Name
        3: 28,   # Email
        4: 12,   # Final Score
        5: 12,   # Skill
        6: 14,   # Experience
        7: 12,   # Domain
        8: 12,   # Education
        9: 12,   # Project
        10: 14,  # Confidence
        11: 35,  # Matched Skills
        12: 30,  # Missing Skills
        13: 35,  # Partial Matches
        14: 16,  # Seniority
        15: 16,  # Trajectory
        16: 50,  # Justification
    }
    
    for col, width in col_widths.items():
        ws.column_dimensions[get_column_letter(col)].width = width
    
    # --- Data rows ---
    score_columns = [4, 5, 6, 7, 8, 9, 10]  # Columns with score values
    
    for row_idx, result in enumerate(results, 2):
        r = result.resume
        s = result.scores
        
        # Format skill lists
        matched_str = ", ".join(s.matched_skills) if s.matched_skills else "—"
        missing_str = ", ".join(s.missing_skills) if s.missing_skills else "—"
        partial_str = "; ".join(
            f"{jd}≈{res} ({prox:.0%})"
            for jd, res, prox in s.partially_matched_skills
        ) if s.partially_matched_skills else "—"
        
        row_data = [
            result.rank,
            r.contact.name or "Unknown",
            r.contact.email or "—",
            round(s.final_score, 4),
            round(s.skill_score, 4),
            round(s.experience_score, 4),
            round(s.domain_score, 4),
            round(s.education_score, 4),
            round(s.project_score, 4),
            round(s.confidence_multiplier, 4),
            matched_str,
            missing_str,
            partial_str,
            s.seniority_alignment or "—",
            s.career_trajectory or "—",
            s.justification or "—",
        ]
        
        for col_idx, value in enumerate(row_data, 1):
            cell = ws.cell(row=row_idx, column=col_idx, value=value)
            cell.font = body_font
            cell.border = thin_border
            
            # Alignment
            if col_idx in (11, 12, 13, 16):
                cell.alignment = wrap_align
            elif col_idx in score_columns:
                cell.alignment = center_align
                cell.number_format = '0.0000'
            else:
                cell.alignment = Alignment(vertical="top")
            
            # Alternating row fill
            if row_idx % 2 == 0:
                cell.fill = alt_fill
            
            # Conditional formatting for score columns
            if col_idx in score_columns and isinstance(value, (int, float)):
                score_font = Font(name="Calibri", size=10, bold=True)
                if value >= 0.75:
                    cell.fill = PatternFill(
                        start_color="D5F5E3", end_color="D5F5E3", fill_type="solid"
                    )
                    cell.font = Font(name="Calibri", size=10, bold=True, color=COLOR_GREEN)
                elif value >= 0.5:
                    cell.fill = PatternFill(
                        start_color="FEF9E7", end_color="FEF9E7", fill_type="solid"
                    )
                    cell.font = Font(name="Calibri", size=10, bold=True, color=COLOR_AMBER)
                else:
                    cell.fill = PatternFill(
                        start_color="FDEDEC", end_color="FDEDEC", fill_type="solid"
                    )
                    cell.font = Font(name="Calibri", size=10, bold=True, color=COLOR_RED)
    
    # --- Freeze header row ---
    ws.freeze_panes = "A2"
    
    # --- Autofilter ---
    last_col = get_column_letter(len(headers))
    last_row = len(results) + 1
    ws.auto_filter.ref = f"A1:{last_col}{last_row}"
    
    # --- Row height ---
    ws.row_dimensions[1].height = 30
    for row_idx in range(2, last_row + 1):
        ws.row_dimensions[row_idx].height = 45
    
    # --- Save ---
    os.makedirs(os.path.dirname(output_path) or '.', exist_ok=True)
    wb.save(output_path)
    
    abs_path = os.path.abspath(output_path)
    logger.info(f"XLSX exported: {abs_path} ({len(results)} candidates)")
    
    return abs_path

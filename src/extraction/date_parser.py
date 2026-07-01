# =============================================================================
# Setu — Robust Date Parser for Indian Resume Formats
# =============================================================================
# Handles the chaotic variety of date formats in Indian resumes:
# DD/MM/YYYY, Mon'YY, Mon YYYY, bare years, "Present", "Till Date", etc.
# =============================================================================

import re
import logging
import datetime
from typing import Optional, Tuple

logger = logging.getLogger(__name__)

# Month name mapping (handles abbreviations and full names)
MONTH_MAP = {
    'jan': 1, 'january': 1,
    'feb': 2, 'february': 2,
    'mar': 3, 'march': 3,
    'apr': 4, 'april': 4,
    'may': 5,
    'jun': 6, 'june': 6,
    'jul': 7, 'july': 7,
    'aug': 8, 'august': 8,
    'sep': 9, 'sept': 9, 'september': 9,
    'oct': 10, 'october': 10,
    'nov': 11, 'november': 11,
    'dec': 12, 'december': 12,
}

# "Present" synonyms used in Indian resumes
PRESENT_SYNONYMS = {
    'present', 'current', 'till date', 'till now', 'ongoing',
    'to date', 'now', 'continue', 'continuing',
}


def parse_date(date_str: str) -> Optional[datetime.date]:
    """Parse a single date string into a datetime.date object.
    
    Handles formats:
    - DD/MM/YYYY, DD-MM-YYYY, DD.MM.YYYY
    - MM/YYYY, MM-YYYY
    - Mon YYYY, Mon'YY, Mon-YYYY (e.g., 'Jan 2020', 'Jan\\'20')
    - YYYY (bare year → Jan 1 of that year)
    - "Present", "Till Date", "Current" → returns None (is_current)
    
    Args:
        date_str: Raw date string
        
    Returns:
        datetime.date or None (None means "present"/current)
    """
    if not date_str:
        return None
    
    cleaned = date_str.strip().lower()
    
    # Remove common prefixes/suffixes
    cleaned = re.sub(r'^(?:from|since|starting)\s+', '', cleaned)
    cleaned = cleaned.strip(' .,;:-')
    
    # Check for "Present" synonyms
    if cleaned in PRESENT_SYNONYMS:
        return None  # Signals "current"
    
    # Pattern 1: DD/MM/YYYY or DD-MM-YYYY or DD.MM.YYYY
    match = re.match(r'^(\d{1,2})[/\-.](\d{1,2})[/\-.](\d{4})$', cleaned)
    if match:
        day, month, year = int(match.group(1)), int(match.group(2)), int(match.group(3))
        # Indian format is DD/MM/YYYY (day first)
        if month > 12 and day <= 12:
            day, month = month, day  # Swap if month > 12
        try:
            return datetime.date(year, min(month, 12), min(day, 28))
        except ValueError:
            return datetime.date(year, min(month, 12), 1)
    
    # Pattern 2: MM/YYYY or MM-YYYY
    match = re.match(r'^(\d{1,2})[/\-.](\d{4})$', cleaned)
    if match:
        month, year = int(match.group(1)), int(match.group(2))
        try:
            return datetime.date(year, min(month, 12), 1)
        except ValueError:
            return datetime.date(year, 1, 1)
    
    # Pattern 3: Mon YYYY, Mon'YY, Mon-YYYY, Mon.YYYY
    match = re.match(
        r"^([a-z]+)['\s.\-,]*(\d{2,4})$", cleaned
    )
    if match:
        month_str = match.group(1)
        year_str = match.group(2)
        
        month = MONTH_MAP.get(month_str[:3])
        if month:
            year = int(year_str)
            if year < 100:
                year += 2000 if year < 50 else 1900
            try:
                return datetime.date(year, month, 1)
            except ValueError:
                pass
    
    # Pattern 4: YYYY (bare year)
    match = re.match(r'^(19|20)\d{2}$', cleaned)
    if match:
        return datetime.date(int(cleaned), 1, 1)
    
    # Pattern 5: Mon DD, YYYY (US format sometimes used)
    match = re.match(
        r'^([a-z]+)\s+(\d{1,2}),?\s*(\d{4})$', cleaned
    )
    if match:
        month = MONTH_MAP.get(match.group(1)[:3])
        if month:
            try:
                return datetime.date(int(match.group(3)), month, int(match.group(2)))
            except ValueError:
                pass
    
    # Fallback: try dateutil if available
    try:
        from dateutil import parser as dateutil_parser
        parsed = dateutil_parser.parse(date_str, dayfirst=True)
        return parsed.date()
    except (ImportError, ValueError, OverflowError):
        pass
    
    logger.debug(f"Could not parse date: '{date_str}'")
    return None


def parse_date_range(text: str) -> Tuple[Optional[datetime.date], Optional[datetime.date], bool]:
    """Parse a date range string into start date, end date, and is_current flag.
    
    Handles formats:
    - 'Jan 2020 - Present'
    - '2019 - 2021'
    - 'Jun 2018 to Dec 2020'
    - '06/2019 - 12/2021'
    - 'July 2017 – March 2019'
    - '01/2020 - Till Date'
    
    Args:
        text: Raw date range string
        
    Returns:
        Tuple of (start_date, end_date, is_current)
        end_date is None and is_current=True for ongoing positions
    """
    if not text:
        return None, None, False
    
    cleaned = text.strip()
    
    # Split on common range separators
    parts = re.split(r'\s*[-–—]\s*|\s+to\s+|\s+till\s+', cleaned, maxsplit=1,
                     flags=re.IGNORECASE)
    
    if len(parts) == 2:
        start_str, end_str = parts[0].strip(), parts[1].strip()
        
        start_date = parse_date(start_str)
        
        # Check if end is a "present" synonym
        if end_str.lower().strip() in PRESENT_SYNONYMS:
            return start_date, None, True
        
        end_date = parse_date(end_str)
        is_current = end_date is None and end_str.lower().strip() not in PRESENT_SYNONYMS
        
        # If end_date parsed but is actually "present"
        if end_date is None:
            is_current = True
        
        return start_date, end_date, is_current
    
    # Single date (no range)
    single_date = parse_date(cleaned)
    return single_date, None, False


def calculate_duration_months(
    start: Optional[datetime.date], 
    end: Optional[datetime.date]
) -> int:
    """Calculate duration in months between two dates.
    
    If end is None (current position), uses today's date.
    
    Args:
        start: Start date
        end: End date (None = present)
        
    Returns:
        Duration in months (minimum 1 if both dates are valid)
    """
    if start is None:
        return 0
    
    if end is None:
        end = datetime.date.today()
    
    # Ensure start is before end
    if start > end:
        start, end = end, start
    
    months = (end.year - start.year) * 12 + (end.month - start.month)
    return max(1, months)  # Minimum 1 month

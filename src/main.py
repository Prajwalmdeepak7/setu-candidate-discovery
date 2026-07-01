# =============================================================================
# Setu — CLI Entry Point
# =============================================================================
# Usage:
#   python -m src.main                           # Run with sample data
#   python -m src.main --resume-dir data/raw/    # Run on your resumes
#   python -m src.main --jd-file path/to/jd.txt  # Custom job description
#   python -m src.main --full-mode               # Use neural models
# =============================================================================

import os
import sys
import logging
import argparse

# Add project root to path
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT_ROOT)

from src.pipeline import run_pipeline, save_pipeline_log


def setup_logging(verbose: bool = False):
    """Configure logging for the pipeline."""
    level = logging.DEBUG if verbose else logging.INFO
    
    logging.basicConfig(
        level=level,
        format='%(asctime)s | %(name)-30s | %(levelname)-7s | %(message)s',
        datefmt='%H:%M:%S',
        handlers=[
            logging.StreamHandler(sys.stdout),
        ]
    )
    
    # Quiet noisy loggers
    logging.getLogger('urllib3').setLevel(logging.WARNING)
    logging.getLogger('PIL').setLevel(logging.WARNING)
    logging.getLogger('matplotlib').setLevel(logging.WARNING)


def main():
    """Main entry point for the Setu pipeline."""
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    if hasattr(sys.stderr, 'reconfigure'):
        sys.stderr.reconfigure(encoding='utf-8', errors='replace')
        
    parser = argparse.ArgumentParser(
        description='Setu — Intelligent Candidate Discovery Engine',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python -m src.main                              # Demo with sample data
  python -m src.main --resume-dir data/raw/resumes/
  python -m src.main --jd-file jd.txt --resume-dir resumes/
  python -m src.main --full-mode                   # Use bge-m3 model
  python -m src.main --use-llm                     # Enable LLM justifications
        """
    )
    
    parser.add_argument(
        '--resume-dir', '-r',
        help='Directory containing resume files (PDF, DOCX, TXT)',
        default=None,
    )
    parser.add_argument(
        '--jd-file', '-j',
        help='Path to job description text file',
        default=None,
    )
    parser.add_argument(
        '--jd-text',
        help='Job description text (direct string)',
        default=None,
    )
    parser.add_argument(
        '--output', '-o',
        help='Output XLSX file path',
        default='outputs/ranked_candidates.xlsx',
    )
    parser.add_argument(
        '--config', '-c',
        help='Path to scoring_weights.yaml config',
        default=None,
    )
    parser.add_argument(
        '--full-mode',
        action='store_true',
        help='Use full neural models (bge-m3) instead of lightweight TF-IDF',
    )
    parser.add_argument(
        '--use-llm',
        action='store_true',
        help='Enable LLM-narrated justifications (requires ANTHROPIC_API_KEY)',
    )
    parser.add_argument(
        '--verbose', '-v',
        action='store_true',
        help='Enable verbose/debug logging',
    )
    
    args = parser.parse_args()
    
    # Setup logging
    setup_logging(args.verbose)
    
    logger = logging.getLogger('setu')
    logger.info("=" * 60)
    logger.info("  SETU — Intelligent Candidate Discovery Engine  ")
    logger.info("  India Runs Hackathon | Track 1: Data & AI      ")
    logger.info("=" * 60)
    
    # Determine lightweight mode
    lightweight = not args.full_mode
    
    if lightweight:
        logger.info("Running in LIGHTWEIGHT mode (TF-IDF embeddings)")
        logger.info("Use --full-mode for neural embeddings (requires model download)")
    else:
        logger.info("Running in FULL mode (bge-m3 neural embeddings)")
    
    # Load JD
    jd_text = args.jd_text
    jd_file = args.jd_file
    
    # Run pipeline
    results, stats = run_pipeline(
        resume_dir=args.resume_dir,
        jd_text=jd_text,
        jd_file=jd_file,
        output_path=args.output,
        config_path=args.config,
        lightweight=lightweight,
        use_llm=args.use_llm,
    )
    
    # Save log
    log_path = os.path.join(
        os.path.dirname(args.output) or 'outputs',
        'pipeline_run_log.txt'
    )
    save_pipeline_log(stats, log_path)
    
    # Print summary
    print("\n" + "=" * 60)
    print("  RESULTS SUMMARY")
    print("=" * 60)
    print(f"  Resumes processed: {stats['resumes_processed']}")
    print(f"  Output file:       {stats['output_file']}")
    print(f"  Duration:          {stats['duration_seconds']:.1f}s")
    print()
    
    print("  Top 5 Candidates:")
    print("  " + "-" * 50)
    for result in results[:5]:
        name = result.resume.contact.name or "Unknown"
        score = result.scores.final_score
        tier = "🟢" if score >= 0.75 else ("🟡" if score >= 0.5 else "🔴")
        print(f"  {tier} #{result.rank} {name:<25} Score: {score:.4f}")
    
    print()
    print(f"  Full results: {stats['output_file']}")
    print(f"  Pipeline log: {log_path}")
    print("=" * 60)
    
    return 0


if __name__ == '__main__':
    sys.exit(main())

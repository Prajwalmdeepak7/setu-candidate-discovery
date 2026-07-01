# 🌉 Setu — Intelligent Candidate Discovery Engine

> **सेतु** (Setu) means "bridge" in Sanskrit — bridging the gap between unstructured Indian resumes and structured, explainable candidate intelligence.

[![Python 3.9+](https://img.shields.io/badge/Python-3.9+-3776AB?logo=python&logoColor=white)](https://python.org)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Hackathon: India Runs](https://img.shields.io/badge/Hackathon-India%20Runs%20Track%201-orange)](https://hack2skill.com)

---

## 🎯 Problem Statement

India's resume ecosystem presents unique challenges that generic ATS (Applicant Tracking Systems) fail to address:

| Challenge | What Existing Tools Do | What Setu Does |
|-----------|----------------------|----------------|
| **Inconsistent headers** ("Technical Proficiencies", "IT Skills", "Areas of Expertise") | Exact keyword match → miss sections | Fuzzy header-alias resolution (rapidfuzz) maps 50+ Indian header variants |
| **Skill naming chaos** ("ReactJS", "React.js", "React JS") | Treat as 3 different skills | 100+ alias normalization → single canonical form |
| **Indian date formats** ("Jan'20", "DD/MM/YYYY", "Till Date") | Fail to parse or misinterpret | Robust parser handles 10+ Indian date conventions |
| **Degree variations** ("B.Tech", "B.E.", "Bachelor of Technology") | No equivalence mapping | Degree equivalence classes for 15+ Indian degree formats |
| **Code-mixed resumes** (Hindi + English in same document) | Crash or ignore non-English | Multilingual embedding (bge-m3) — matches natively without translation |
| **Related-but-different skills** (JD: "React" → Candidate: "Next.js") | Hard miss (0% match) | Skill proximity graph gives **partial credit** (Next.js ≈ 78% React) |
| **Black-box scoring** | "Match: 73%" with no explanation | Full sub-score breakdown + natural-language justification per candidate |

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    INPUT LAYER                              │
│  📄 Resumes (PDF/DOCX/Scanned)    📋 Job Description       │
└──────────┬─────────────────────────────────┬────────────────┘
           │                                 │
           ▼                                 ▼
┌──────────────────────┐         ┌──────────────────────┐
│   INGESTION          │         │   JD PARSER          │
│  • pdfplumber (pri)  │         │  • Must-have skills  │
│  • PyMuPDF (fallback)│         │  • Nice-to-have      │
│  • PaddleOCR (scan)  │         │  • Domain context    │
│  • parse_confidence  │         │  • Seniority level   │
└──────────┬───────────┘         └──────────┬───────────┘
           │                                 │
           ▼                                 │
┌──────────────────────┐                     │
│   PARSING            │                     │
│  • Fuzzy header      │                     │
│    alias resolver     │                     │
│  • Heuristic fallback│                     │
│  • 50+ Indian header │                     │
│    variants           │                     │
└──────────┬───────────┘                     │
           │                                 │
           ▼                                 │
┌──────────────────────┐                     │
│   EXTRACTION         │                     │
│  • NER (spaCy)       │                     │
│  • Skill normalizer  │                     │
│  • Degree normalizer │                     │
│  • Date parser       │                     │
│  • Contact extractor │                     │
└──────────┬───────────┘                     │
           │                                 │
           ▼                                 ▼
┌─────────────────────────────────────────────────────────────┐
│                 MATCHING & SCORING LAYER                     │
│                                                              │
│  ┌─────────────────┐  ┌──────────────────┐                  │
│  │  Skill Taxonomy  │  │  Bi-Encoder      │                  │
│  │  Proximity Graph │  │  (bge-m3/TF-IDF) │                  │
│  │  (partial credit)│  │  + FAISS Index   │                  │
│  └────────┬────────┘  └────────┬─────────┘                  │
│           │                     │                            │
│           ▼                     ▼                            │
│  ┌──────────────────────────────────────────┐                │
│  │  DETERMINISTIC SCORING ENGINE            │                │
│  │                                          │                │
│  │  FinalScore = (w1·S_skill + w2·S_exp    │                │
│  │    + w3·S_domain + w4·S_edu             │                │
│  │    + w5·S_project) × C                  │                │
│  │                                          │                │
│  │  S_skill:  Exact + proximity match       │                │
│  │  S_exp:    Recency decay + seniority     │                │
│  │  S_domain: Embedding similarity          │                │
│  │  S_edu:    Degree level + field match    │                │
│  │  S_project: Tech overlap + relevance     │                │
│  │  C:        Confidence multiplier          │                │
│  └──────────────────────────────────────────┘                │
└──────────────────────────────┬───────────────────────────────┘
                               │
                               ▼
┌─────────────────────────────────────────────────────────────┐
│                    OUTPUT LAYER                              │
│                                                              │
│  ┌──────────────┐  ┌───────────────┐  ┌──────────────────┐  │
│  │ Explainability│  │  LLM Narrator │  │  XLSX Exporter   │  │
│  │ Breakdown     │  │  (optional,   │  │  • Color tiers   │  │
│  │ • Sub-scores  │  │   post-hoc,   │  │  • Frozen header │  │
│  │ • Top matches │  │   NEVER       │  │  • Autofilter    │  │
│  │ • Skill gaps  │  │   affects     │  │  • Wrapped text  │  │
│  │               │  │   scores!)    │  │                  │  │
│  └──────────────┘  └───────────────┘  └──────────────────┘  │
└─────────────────────────────────────────────────────────────┘
```

---

## 🧮 Scoring Formula — Deterministic & Explainable

```
FinalScore = (w₁·S_skill + w₂·S_exp + w₃·S_domain + w₄·S_edu + w₅·S_project) × C
```

| Component | Weight | What It Measures | How It's Computed |
|-----------|--------|------------------|-------------------|
| **S_skill** | 0.35 | Skill alignment | Exact match + skill graph proximity (partial credit) |
| **S_exp** | 0.30 | Experience relevance | Recency-weighted skill usage + seniority alignment |
| **S_domain** | 0.15 | Domain fit | Embedding similarity (experience text ↔ JD domain) |
| **S_edu** | 0.10 | Education match | Degree level comparison + field relevance |
| **S_project** | 0.10 | Project relevance | Technology overlap + description similarity |
| **C** | multiplier | Parse confidence | Reduced when key sections fail to parse |

### Why Deterministic?

- **No randomness**: All operations use sorted iterations to ensure consistent floating-point accumulation
- **Reproducibility guarantee**: Unit test runs scoring twice on identical inputs, asserts exact equality
- **Configurable**: All weights live in `config/scoring_weights.yaml` — change them, get different (but still deterministic) results
- **No hidden ML influence**: The optional LLM narration layer is strictly post-hoc — it generates a sentence FROM the scores but never modifies them

### What Makes Setu Unique?

1. **Skill Proximity Graph**: "React" in JD + "Next.js" on resume = 78% match, not 0%
2. **Recency Decay**: Skills used recently matter more (exponential half-life = 3 years)
3. **Confidence Multiplier**: Poorly-parsed resumes get penalized scores, not wrong scores
4. **Career Trajectory Detection**: Ascending, lateral, descending — informational, not punitive
5. **Zero-Cloud Architecture**: All ML runs locally — no data leaves your machine

---

## 🚀 Quick Start

### Prerequisites

- Python 3.9+
- pip

### Installation

```bash
# Clone the repository
git clone https://github.com/YOUR_USERNAME/setu-candidate-discovery.git
cd setu-candidate-discovery

# Install dependencies
pip install -r requirements.txt

# Download spaCy model (optional, for full NER)
python -m spacy download en_core_web_sm
```

### Run with Sample Data (Demo)

```bash
python -m src.main
```

This runs the full pipeline on 8 synthetic Indian-style resumes against a sample Senior Full-Stack Developer JD, producing `outputs/ranked_candidates.xlsx`.

### Run with Your Own Data

```bash
# Point to your resume directory and JD file
python -m src.main \
  --resume-dir path/to/resumes/ \
  --jd-file path/to/job_description.txt \
  --output outputs/my_results.xlsx

# Enable full neural embeddings (requires ~1.5GB model download)
python -m src.main --full-mode --resume-dir data/raw/

# Enable LLM-narrated justifications
export ANTHROPIC_API_KEY=your_key_here
python -m src.main --use-llm
```

### Run Tests

```bash
pytest tests/ -v
```

---

## 📊 Sample Output

After running the pipeline, `outputs/ranked_candidates.xlsx` contains:

| Rank | Name | Final Score | Skill | Exp | Domain | Edu | Project | Justification |
|------|------|:-----------:|:-----:|:---:|:------:|:---:|:-------:|---------------|
| 1 | Ananya Sharma | 🟢 0.82 | 0.91 | 0.85 | 0.72 | 1.00 | 0.65 | Strong skill alignment (matched: React, Node.js, PostgreSQL)... |
| 2 | Amit Verma | 🟢 0.76 | 0.78 | 0.90 | 0.68 | 1.00 | 0.70 | Strong experience relevance; gaps in React... |
| 3 | Sneha Reddy | 🟡 0.61 | 0.55 | 0.72 | 0.58 | 0.90 | 0.60 | Moderate skill alignment; DevOps focus... |

Color coding: 🟢 ≥ 0.75 | 🟡 0.50–0.75 | 🔴 < 0.50

---

## 📁 Project Structure

```
setu-candidate-discovery/
├── README.md                  # This file
├── LICENSE                    # MIT License
├── requirements.txt           # Pinned Python dependencies
├── .gitignore                 # Python/ML artifacts exclusions
├── config/
│   └── scoring_weights.yaml   # All scoring weights & pipeline config
├── data/
│   ├── raw/                   # Place resume files here
│   │   └── sample_resumes/    # Pre-loaded sample resumes
│   ├── processed/             # Intermediate processed data
│   └── sample_data.py         # Sample resume/JD generator
├── src/
│   ├── models.py              # Core data models (ParsedResume, ScoreBreakdown, etc.)
│   ├── pipeline.py            # End-to-end pipeline orchestrator
│   ├── main.py                # CLI entry point
│   ├── ingestion/             # PDF, DOCX, OCR loaders
│   ├── parsing/               # Section parser + heuristic fallback
│   ├── extraction/            # NER, skill/degree/date normalizers
│   ├── language/              # Language detection + transliteration
│   ├── taxonomy/              # Skill proximity graph
│   ├── embeddings/            # Bi-encoder + FAISS + cross-encoder
│   ├── scoring/               # Deterministic scoring engine
│   ├── explainability/        # Score breakdown + LLM narrator
│   └── export/                # XLSX generation with formatting
├── tests/                     # Unit tests
├── notebooks/                 # Exploratory analysis
└── outputs/
    ├── ranked_candidates.xlsx  # Pipeline output
    └── pipeline_run_log.txt    # Run statistics
```

---

## ⚙️ Configuration

Edit `config/scoring_weights.yaml` to adjust:

```yaml
scoring_weights:
  skill: 0.35        # Skill match importance
  experience: 0.30   # Experience relevance
  domain: 0.15       # Industry/domain fit
  education: 0.10    # Degree alignment
  project: 0.10      # Project relevance

recency_decay:
  half_life_years: 3.0  # Skill usage half-life

taxonomy:
  proximity_threshold: 0.55  # Min similarity for partial skill credit
  partial_credit_factor: 0.6 # How much credit partial matches get
```

---

## ⚠️ Known Limitations

1. **OCR**: PaddleOCR requires separate installation (`paddlepaddle` + `paddleocr`) — not included in default requirements due to platform-specific builds
2. **Language detection**: Full fastText lid.176 model (~125MB) not bundled; falls back to Unicode script detection
3. **Full embedding mode**: Requires downloading BAAI/bge-m3 (~1.5GB); lightweight TF-IDF mode works out of the box
4. **Job title parsing**: Seniority inference from Indian job titles is heuristic-based and may miss non-standard titles
5. **Scanned resume quality**: OCR accuracy depends on scan quality; highly stylized resume templates may reduce parse confidence

---

## 🔮 Future Work

- [ ] **Web UI**: Streamlit/Gradio dashboard for interactive exploration
- [ ] **Batch API**: FastAPI endpoint for programmatic access
- [ ] **ESCO Integration**: Full ESCO taxonomy import for skill graph
- [ ] **Bias Auditing**: Statistical parity checks across demographic groups
- [ ] **Resume Deduplication**: Detect and merge duplicate candidate submissions
- [ ] **Incremental Indexing**: FAISS index persistence for large-scale datasets
- [ ] **Active Learning**: Recruiter feedback loop to calibrate scoring weights
- [ ] **Regional Language OCR**: PaddleOCR with Hindi/Tamil/Telugu language packs

---

## 📜 License

MIT License — see [LICENSE](LICENSE) for details.

---

## 🏆 Built For

**India Runs Hackathon** — Track 1: The Data & AI Challenge  
Hosted by [Redrob](https://redrob.io) on [Hack2skill](https://hack2skill.com)

*Setu: Because every candidate deserves a bridge to the right opportunity.* 🌉

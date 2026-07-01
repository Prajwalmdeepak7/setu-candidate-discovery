# =============================================================================
# Setu — Streamlit Web Interface (Interactive Prototype / Demo App)
# =============================================================================
# A premium, high-performance web interface for demonstrating Setu's
# capabilities. Allows users to upload resumes, input a JD, adjust scoring
# weights dynamically, view ranked candidates, inspect interactive charts
# for candidate breakdowns, and download the formatted Excel report.
# =============================================================================

import os
import sys
import tempfile
import pandas as pd
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go

# Add project root to path
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT_ROOT)

from src.pipeline import run_pipeline, parse_job_description
from src.scoring.scoring_engine import load_weights
from src.data_generator = None # Handled via demo mode fallback

# Page Configuration for Premium Aesthetic
st.set_page_config(
    page_title="Setu — Candidate Discovery Engine",
    page_icon="🌉",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom Styling (Premium Slate/Teal design system with subtle gradients)
st.markdown("""
<style>
    /* Gradient Main Title */
    .gradient-text {
        background: linear-gradient(135deg, #1abc9c, #3498db);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        font-weight: 800;
        font-size: 3rem;
        margin-bottom: 0.2rem;
    }
    .subtitle-text {
        color: #7f8c8d;
        font-size: 1.1rem;
        margin-bottom: 2rem;
    }
    /* Stat Cards */
    .metric-card {
        background-color: #1f2937;
        border-radius: 12px;
        padding: 1.5rem;
        border: 1px solid #374151;
        box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1);
        text-align: center;
    }
    .metric-value {
        font-size: 2.2rem;
        font-weight: 700;
        color: #1abc9c;
    }
    .metric-label {
        color: #9ca3af;
        font-size: 0.9rem;
        text-transform: uppercase;
        letter-spacing: 0.05em;
    }
</style>
""", unsafe_allow_html=True)


def main():
    # Sidebar Setup
    st.sidebar.image("https://img.icons8.com/color/96/bridge.png", width=80)
    st.sidebar.markdown("### **Setu Configuration**")
    
    # 1. Mode selection
    demo_mode = st.sidebar.toggle("Use Synthetic Demo Data", value=True, 
                                  help="Disable to upload custom resumes")
    
    lightweight_mode = st.sidebar.toggle("Lightweight Mode (TF-IDF)", value=True,
                                         help="Use fast TF-IDF embeddings instead of heavy BGE-M3 models")

    # 2. Dynamic Weights Calibration
    st.sidebar.markdown("---")
    st.sidebar.markdown("#### **Calibration Weights**")
    st.sidebar.info("Adjust scoring metrics. Total must sum to 100%.")
    
    w_skill = st.sidebar.slider("Skills Match Weight (%)", 0, 100, 35, 5)
    w_exp = st.sidebar.slider("Experience Weight (%)", 0, 100, 30, 5)
    w_domain = st.sidebar.slider("Domain Fit Weight (%)", 0, 100, 15, 5)
    w_edu = st.sidebar.slider("Education Weight (%)", 0, 100, 10, 5)
    w_project = st.sidebar.slider("Project Relevance Weight (%)", 0, 100, 10, 5)
    
    total_w = w_skill + w_exp + w_domain + w_edu + w_project
    if total_w != 100:
        st.sidebar.error(f"Total Weights: {total_w}% (Must sum to 100%)")
    else:
        st.sidebar.success("Weights aligned! (Sums to 100%)")

    # App Header
    st.markdown('<h1 class="gradient-text">सेतु — Setu</h1>', unsafe_allow_html=True)
    st.markdown('<p class="subtitle-text">Intelligent Candidate Discovery Engine for India Runs Hackathon</p>', unsafe_allow_html=True)

    # Core Input Columns
    col_left, col_right = st.columns([1, 1])

    with col_left:
        st.subheader("📋 Job Description Source")
        
        # Prepopulate with sample JD
        from data.sample_data import get_sample_job_description
        default_jd = get_sample_job_description()
        
        jd_input = st.text_area(
            "Enter Job Requirements / Role Details:",
            value=default_jd,
            height=300,
            help="Specify skills, responsibilities, domain focus, and education qualifications."
        )

    with col_right:
        st.subheader("📄 Resume Uploads")
        
        if demo_mode:
            st.info("💡 **Demo Mode Active**: 8 synthetic Indian resumes (covering various experience levels, skills formats, and code-mixed Hindi) are automatically pre-loaded.")
            uploaded_files = []
        else:
            uploaded_files = st.file_uploader(
                "Upload Resume Documents:",
                type=["pdf", "docx", "txt"],
                accept_multiple_files=True,
                help="Select one or more candidate resumes."
            )
            if not uploaded_files:
                st.warning("Please upload at least one candidate resume or switch on 'Use Synthetic Demo Data' in the sidebar.")

    # Calibration Weights Override logic
    custom_weights = None
    if total_w == 100:
        custom_weights = {
            'skill': w_skill / 100.0,
            'experience': w_exp / 100.0,
            'domain': w_domain / 100.0,
            'education': w_edu / 100.0,
            'project': w_project / 100.0
        }

    # Action trigger
    trigger_disabled = (not demo_mode and not uploaded_files) or (total_w != 100)
    
    if st.button("🚀 Process & Discovery Candidates", use_container_width=True, disabled=trigger_disabled):
        with st.spinner("Executing parsing, mapping taxonomy proximity, and matching semantic vectors..."):
            
            # Setup custom weights config temporarily if provided
            temp_config_path = None
            if custom_weights:
                import yaml
                temp_dir = tempfile.gettempdir()
                temp_config_path = os.path.join(temp_dir, 'custom_weights.yaml')
                config_data = {
                    'scoring_weights': custom_weights,
                    'recency_decay': {'half_life_years': 3.0, 'min_weight': 0.1},
                    'confidence': {'threshold': 0.5, 'penalty_per_failed_section': 0.05, 'min_multiplier': 0.7},
                    'taxonomy': {'proximity_threshold': 0.55, 'partial_credit_factor': 0.6}
                }
                with open(temp_config_path, 'w') as f:
                    yaml.dump(config_data, f)
            
            # Handle uploaded files
            resume_paths = []
            temp_files = []
            
            if not demo_mode and uploaded_files:
                for f in uploaded_files:
                    suffix = os.path.splitext(f.name)[1]
                    tf = tempfile.NamedTemporaryFile(delete=False, suffix=suffix)
                    tf.write(f.read())
                    tf.close()
                    resume_paths.append(tf.name)
                    temp_files.append(tf.name)
            
            # Execute Pipeline
            try:
                results, stats = run_pipeline(
                    resume_files=resume_paths if not demo_mode else None,
                    jd_text=jd_input,
                    output_path='outputs/ranked_candidates.xlsx',
                    config_path=temp_config_path,
                    lightweight=lightweight_mode
                )
                
                # Cleanup temp files
                for tf in temp_files:
                    try:
                        os.unlink(tf)
                    except:
                        pass
                if temp_config_path and os.path.exists(temp_config_path):
                    os.unlink(temp_config_path)
                
                # Success view
                st.balloons()
                st.success("Analysis complete!")
                
                # Statistics row
                st.markdown("---")
                stat_col1, stat_col2, stat_col3 = st.columns(3)
                with stat_col1:
                    st.markdown(f'<div class="metric-card"><div class="metric-value">{stats["resumes_processed"]}</div><div class="metric-label">Resumes Evaluated</div></div>', unsafe_allow_html=True)
                with stat_col2:
                    st.markdown(f'<div class="metric-card"><div class="metric-value">{stats["duration_seconds"]}s</div><div class="metric-label">Engine Latency</div></div>', unsafe_allow_html=True)
                with stat_col3:
                    st.markdown(f'<div class="metric-card"><div class="metric-value">{stats["top_score"]:.2f}</div><div class="metric-label">Top Discovery Score</div></div>', unsafe_allow_html=True)
                
                # Results table
                st.markdown("---")
                st.subheader("🏆 Candidate Standings")
                
                # Prepare data table
                df_data = []
                for r in results:
                    df_data.append({
                        "Rank": r.rank,
                        "Name": r.resume.contact.name or "Unknown",
                        "Email": r.resume.contact.email or "—",
                        "Final Score": r.scores.final_score,
                        "Skills Score": r.scores.skill_score,
                        "Experience Score": r.scores.experience_score,
                        "Domain Score": r.scores.domain_score,
                        "Education Score": r.scores.education_score,
                        "Projects Score": r.scores.project_score,
                        "Justification": r.scores.justification
                    })
                
                df = pd.DataFrame(df_data)
                st.dataframe(
                    df.style.background_gradient(cmap="viridis", subset=["Final Score"]),
                    use_container_width=True,
                    hide_index=True
                )
                
                # Download XLSX block
                if os.path.exists('outputs/ranked_candidates.xlsx'):
                    with open('outputs/ranked_candidates.xlsx', 'rb') as f:
                        st.download_button(
                            label="📥 Download Formatted XLSX Report",
                            data=f,
                            file_name="ranked_candidates.xlsx",
                            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                            use_container_width=True
                        )
                
                # Charts section
                st.markdown("---")
                st.subheader("📊 Visual Sub-Score Comparison")
                
                fig = px.bar(
                    df,
                    x="Name",
                    y=["Skills Score", "Experience Score", "Domain Score", "Education Score", "Projects Score"],
                    title="Evaluation Category Breakdown per Candidate",
                    barmode="group",
                    color_discrete_sequence=px.colors.qualitative.Pastel
                )
                fig.update_layout(template="plotly_dark")
                st.plotly_chart(fig, use_container_width=True)

            except Exception as e:
                st.error(f"Execution Error: {e}")
                st.exception(e)


if __name__ == '__main__':
    main()

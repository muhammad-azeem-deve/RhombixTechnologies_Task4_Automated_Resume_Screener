import streamlit as st
import os
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path
import json

from src.utils.config import RESUMES_DIR, REPORTS_DIR, SHORTLIST_THRESHOLD, REVIEW_THRESHOLD
from src.utils.logger import get_logger
from src.database.db_manager import (
    init_db,
    save_candidate_and_extracted_details,
    save_job_requirements,
    save_screening_result,
    get_latest_job_requirements,
    get_candidates_list,
    get_candidate_details,
    update_candidate_status
)
from src.parser.resume_parser import extract_text
from src.nlp.nlp_engine import (
    extract_name,
    extract_contact_info,
    extract_skills,
    extract_experience,
    extract_education
)
from src.matching.matching_engine import match_candidate
from src.ml.ml_pipeline import predict_suitability, train_model
from src.email.email_service import send_shortlist_email, send_rejection_email, send_hr_summary_email
from src.reports.report_generator import generate_excel_report, generate_csv_report, generate_pdf_report
from src.utils.sample_generator import generate_all_samples

# Initialize SQLite Database
init_db()

logger = get_logger("gui")

# Streamlit Page Setup
st.set_page_config(
    page_title="Automated Resume Screener & Candidate Shortlist System",
    page_icon="💼",
    layout="wide"
)

# Premium Custom Styling
st.markdown("""
    <style>
    .main {
        background-color: #f4f6fa;
    }
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
    }
    .stTabs [data-baseweb="tab"] {
        background-color: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 6px 6px 0px 0px;
        padding: 10px 20px;
        font-weight: 600;
        color: #4a5568;
    }
    .stTabs [data-baseweb="tab"]:hover {
        color: #1f497d;
    }
    .stTabs [aria-selected="true"] {
        background-color: #1f497d !important;
        color: #ffffff !important;
        border-color: #1f497d !important;
    }
    .metric-container {
        background-color: #ffffff;
        padding: 20px;
        border-radius: 8px;
        box-shadow: 0 4px 6px rgba(0, 0, 0, 0.03);
        border-left: 4px solid #1f497d;
        text-align: center;
    }
    .metric-label {
        font-size: 14px;
        color: #718096;
        font-weight: 500;
        margin-bottom: 5px;
    }
    .metric-value {
        font-size: 28px;
        color: #1f497d;
        font-weight: 700;
    }
    </style>
""", unsafe_allow_html=True)

st.title("💼 Intelligent Resume Screening & Shortlisting System")
st.caption("A production-ready NLP & Machine Learning platform for HR departments to scan, evaluate, and rank resumes.")

# Get Latest Job Settings or Initialize Defaults
active_job = get_latest_job_requirements()
if not active_job:
    default_reqs = {
        "required_skills": ["Python", "SQL", "Git"],
        "preferred_skills": ["Machine Learning", "Docker", "AWS"],
        "min_experience": 2.0,
        "education_requirements": "BS Computer Science",
        "preferred_certifications": ["AWS Certified"]
    }
    job_id = save_job_requirements("Software Developer / Data Scientist", default_reqs)
    active_job = get_latest_job_requirements()
else:
    job_id = active_job["id"]

# Sidebar Job Settings Configuration
with st.sidebar:
    st.image("https://img.icons8.com/color/120/resume.png", width=90)
    st.header("🎯 Job Requirements Profile")
    
    with st.form("job_profile_form"):
        job_title = st.text_input("Job Title", value=active_job.get("title", "Software Developer / Data Scientist"))
        min_exp = st.slider("Minimum Experience (Years)", min_value=0.0, max_value=15.0, value=float(active_job.get("min_experience", 2.0)), step=0.5)
        edu_req = st.selectbox("Min Degree Level Required", options=["Associate/Diploma", "BS Computer Science", "BS Information Technology", "MS Data Science", "MS Computer Science", "MBA", "PhD Computer Science", "No Degree Required"], index=3)
        
        req_skills_str = st.text_area("Required Skills (Comma-separated)", value=", ".join(active_job.get("required_skills", [])))
        pref_skills_str = st.text_area("Preferred Skills (Comma-separated)", value=", ".join(active_job.get("preferred_skills", [])))
        pref_certs_str = st.text_area("Preferred Certifications (Comma-separated)", value=", ".join(active_job.get("preferred_certifications", [])))
        
        submit_job = st.form_submit_button("Save Requirements & Recalculate")
        
        if submit_job:
            reqs = {
                "required_skills": [s.strip() for s in req_skills_str.split(",") if s.strip()],
                "preferred_skills": [s.strip() for s in pref_skills_str.split(",") if s.strip()],
                "min_experience": min_exp,
                "education_requirements": edu_req,
                "preferred_certifications": [c.strip() for c in pref_certs_str.split(",") if c.strip()]
            }
            job_id = save_job_requirements(job_title, reqs)
            
            # Recalculate matching scores for all scanned resumes under new rules
            candidates = get_candidates_list(job_id)
            if candidates:
                for cand in candidates:
                    cand_details = get_candidate_details(cand["candidate_id"])
                    scores = match_candidate(cand_details, reqs, cand_details["extracted_text"], f"{job_title} " + " ".join(reqs["required_skills"] + reqs["preferred_skills"]))
                    ml_pred = predict_suitability(scores)
                    save_screening_result(cand["candidate_id"], job_id, scores, ml_pred)
                    
            st.success("Requirements saved! Scores recalculated.")
            st.rerun()

# Tabs
tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "📊 Dashboard & Upload", 
    "🎯 Screening & Rankings", 
    "👤 Candidate Profile Inspector",
    "📈 Analytics & ML Performance", 
    "⚙️ Settings & Mock SMTP"
])

# Candidate Data fetch
candidates = get_candidates_list(job_id) if job_id else []

# Tab 1: Dashboard & Upload
with tab1:
    st.subheader("Dashboard Overview")
    
    # Metrics display
    scanned_count = len(candidates)
    shortlisted_count = sum(1 for c in candidates if c.get("status") == "Shortlisted")
    review_count = sum(1 for c in candidates if c.get("status") == "Review")
    rejected_count = sum(1 for c in candidates if c.get("status") == "Rejected")
    avg_score = np.mean([c.get("weighted_score", 0.0) for c in candidates]) if candidates else 0.0
    
    col1, col2, col3, col4, col5 = st.columns(5)
    with col1:
        st.markdown(f'<div class="metric-container"><div class="metric-label">Scanned Resumes</div><div class="metric-value">{scanned_count}</div></div>', unsafe_allow_html=True)
    with col2:
        st.markdown(f'<div class="metric-container"><div class="metric-label" style="color: #2e7d32;">Shortlisted</div><div class="metric-value" style="color: #2e7d32;">{shortlisted_count}</div></div>', unsafe_allow_html=True)
    with col3:
        st.markdown(f'<div class="metric-container"><div class="metric-label" style="color: #d89b00;">Under Review</div><div class="metric-value" style="color: #d89b00;">{review_count}</div></div>', unsafe_allow_html=True)
    with col4:
        st.markdown(f'<div class="metric-container"><div class="metric-label" style="color: #c62828;">Rejected</div><div class="metric-value" style="color: #c62828;">{rejected_count}</div></div>', unsafe_allow_html=True)
    with col5:
        st.markdown(f'<div class="metric-container"><div class="metric-label">Avg Match Score</div><div class="metric-value">{avg_score:.1f}%</div></div>', unsafe_allow_html=True)
        
    st.write("---")
    
    col_left, col_right = st.columns(2)
    
    with col_left:
        st.subheader("Upload Candidate Resumes")
        st.info("Supported file types: PDF and DOCX. You can upload multiple resumes at once.")
        uploaded_files = st.file_uploader("Choose PDF or DOCX Resumes", type=["pdf", "docx"], accept_multiple_files=True)
        
        run_screening = st.button("🚀 Run Screening Pipeline")
        
        if run_screening and uploaded_files:
            progress_bar = st.progress(0)
            status_text = st.empty()
            
            job_reqs = get_latest_job_requirements()
            job_desc_raw = f"{job_reqs['title']} " + " ".join(job_reqs['required_skills'] + job_reqs['preferred_skills'])
            
            for idx, uploaded_file in enumerate(uploaded_files):
                # Save file to disk
                file_path = RESUMES_DIR / uploaded_file.name
                with open(file_path, "wb") as f:
                    f.write(uploaded_file.getbuffer())
                    
                status_text.text(f"Parsing {uploaded_file.name} ({idx + 1}/{len(uploaded_files)})...")
                
                # 1. Parse Text
                text = extract_text(file_path)
                
                if text:
                    # 2. Extract Details
                    name = extract_name(text)
                    contacts = extract_contact_info(text)
                    skills = extract_skills(text)
                    exp_years, roles = extract_experience(text)
                    edu = extract_education(text)
                    
                    candidate_info = {
                        "name": name,
                        "email": contacts.get("email", f"no-email-{idx}@example.com"),
                        "phone": contacts.get("phone", ""),
                        "location": contacts.get("location", ""),
                        "linkedin": contacts.get("linkedin", ""),
                        "github": contacts.get("github", ""),
                        "portfolio": contacts.get("portfolio", ""),
                        "skills": skills,
                        "experience": {"roles": roles, "years": exp_years},
                        "education": edu
                    }
                    
                    # 3. Save Candidate & Details to Database
                    candidate_id = save_candidate_and_extracted_details(candidate_info, text, str(file_path))
                    
                    # 4. Score Match
                    scores = match_candidate(
                        {
                            "technical_skills": skills.get("technical", []),
                            "soft_skills": skills.get("soft", []),
                            "years_of_experience": exp_years,
                            "degrees": edu.get("degrees", []),
                            "certifications": edu.get("certifications", [])
                        },
                        job_reqs,
                        text,
                        job_desc_raw
                    )
                    
                    # 5. Predict ML suitability
                    ml_pred = predict_suitability(scores)
                    
                    # 6. Save Screening Result
                    save_screening_result(candidate_id, job_reqs["id"], scores, ml_pred)
                    
                progress_bar.progress((idx + 1) / len(uploaded_files))
                
            st.success("Screening successfully completed!")
            st.rerun()
            
    with col_right:
        st.subheader("⚡ Quick Start: Load Sample Resumes")
        st.write("Don't have resumes ready? Generate 5 professional sample resumes (PDF/DOCX) representing different positions, qualifications, and backgrounds to see the system in action instantly.")
        load_samples = st.button("Generate & Scrutinize 5 Sample Resumes")
        
        if load_samples:
            status_text_s = st.empty()
            status_text_s.info("Generating sample files in data/sample_resumes/...")
            sample_paths = generate_all_samples()
            
            job_reqs = get_latest_job_requirements()
            job_desc_raw = f"{job_reqs['title']} " + " ".join(job_reqs['required_skills'] + job_reqs['preferred_skills'])
            
            for idx, file_path in enumerate(sample_paths):
                status_text_s.info(f"Screening sample resume: {file_path.name}...")
                text = extract_text(file_path)
                
                if text:
                    # Save a copy to resumes/ directory
                    dest_path = RESUMES_DIR / file_path.name
                    with open(dest_path, "wb") as f:
                        f.write(file_path.read_bytes())
                        
                    name = extract_name(text)
                    contacts = extract_contact_info(text)
                    skills = extract_skills(text)
                    exp_years, roles = extract_experience(text)
                    edu = extract_education(text)
                    
                    candidate_info = {
                        "name": name,
                        "email": contacts.get("email"),
                        "phone": contacts.get("phone"),
                        "location": contacts.get("location"),
                        "linkedin": contacts.get("linkedin"),
                        "github": contacts.get("github"),
                        "portfolio": contacts.get("portfolio"),
                        "skills": skills,
                        "experience": {"roles": roles, "years": exp_years},
                        "education": edu
                    }
                    
                    candidate_id = save_candidate_and_extracted_details(candidate_info, text, str(dest_path))
                    
                    scores = match_candidate(
                        {
                            "technical_skills": skills.get("technical", []),
                            "soft_skills": skills.get("soft", []),
                            "years_of_experience": exp_years,
                            "degrees": edu.get("degrees", []),
                            "certifications": edu.get("certifications", [])
                        },
                        job_reqs,
                        text,
                        job_desc_raw
                    )
                    
                    ml_pred = predict_suitability(scores)
                    save_screening_result(candidate_id, job_reqs["id"], scores, ml_pred)
                    
            status_text_s.empty()
            st.success("Sample database loaded successfully!")
            st.rerun()

# Tab 2: Screening Board & Rankings
with tab2:
    st.subheader("Screened Candidate rankings")
    
    if not candidates:
        st.warning("No candidates screened yet. Upload resumes or load samples to populate results.")
    else:
        # Search & Filter Layout
        col_search, col_status, col_skill = st.columns([2, 1, 1])
        
        with col_search:
            search_query = st.text_input("🔍 Search Candidates (Name / Email)", value="")
        with col_status:
            status_filter = st.selectbox("Filter by Status", options=["All", "Shortlisted", "Review", "Rejected"])
        with col_skill:
            # Get list of unique technical skills across all scanned candidates
            all_skills = set()
            for c in candidates:
                all_skills.update(c.get("technical_skills", []))
            skill_filter = st.selectbox("Filter by Skill Presence", options=["All"] + sorted(list(all_skills)))
            
        # Perform Filtering
        filtered_candidates = candidates.copy()
        
        if search_query:
            filtered_candidates = [c for c in filtered_candidates if search_query.lower() in c["name"].lower() or search_query.lower() in c["email"].lower()]
            
        if status_filter != "All":
            filtered_candidates = [c for c in filtered_candidates if c["status"] == status_filter]
            
        if skill_filter != "All":
            filtered_candidates = [c for c in filtered_candidates if skill_filter.lower() in [s.lower() for s in c.get("technical_skills", [])]]
            
        # Display Candidates List DataFrame
        df_display_list = []
        for rank, c in enumerate(filtered_candidates, 1):
            edu_degree = c.get("education")[0].get("degree", "N/A") if c.get("education") else "N/A"
            df_display_list.append({
                "Rank": rank,
                "Candidate ID": c["candidate_id"],
                "Name": c["name"],
                "Email": c["email"],
                "Exp (Yrs)": c["years_of_experience"],
                "Highest Degree": edu_degree,
                "Match Score": f"{c['weighted_score']:.1f}%",
                "ML Rec": "Suitable" if c["ml_prediction"] == 1 else "Not Suitable",
                "Status": c["status"]
            })
            
        df_display = pd.DataFrame(df_display_list)
        
        if df_display.empty:
            st.info("No candidates match your search/filter parameters.")
        else:
            st.dataframe(df_display.set_index("Rank"), use_container_width=True)
            
            # Action Panel for Single Candidate Status update
            st.subheader("✏️ Manage Candidate Status & Notify")
            
            col_sel, col_stat, col_btn = st.columns([2, 1, 1])
            with col_sel:
                selected_candidate_name = st.selectbox("Select Candidate to Update", options=[c["name"] for c in filtered_candidates])
                selected_cand = next(c for c in filtered_candidates if c["name"] == selected_candidate_name)
            with col_stat:
                new_status = st.selectbox("Set New Status", options=["Shortlisted", "Review", "Rejected"], index=["Shortlisted", "Review", "Rejected"].index(selected_cand["status"]))
            with col_btn:
                st.write("") # vertical spacing
                st.write("") # vertical spacing
                update_btn = st.button("Apply Status Change")
                
                if update_btn:
                    update_candidate_status(selected_cand["candidate_id"], job_id, new_status)
                    st.success(f"Updated status of {selected_cand['name']} to {new_status}!")
                    st.rerun()
                    
            # Bulk Action Notifier Buttons
            st.subheader("📧 Bulk Email Notifications")
            col_e1, col_e2, col_e3 = st.columns(3)
            
            with col_e1:
                send_sl = st.button("📩 Send Shortlisted Email to Qualified")
                if send_sl:
                    sl_list = [c for c in candidates if c["status"] == "Shortlisted"]
                    sent_count = 0
                    for c in sl_list:
                        if send_shortlist_email(c["candidate_id"], c["name"], c["email"], job_title):
                            sent_count += 1
                    st.success(f"Shortlisted notifications processed. Total sent: {sent_count}.")
            with col_e2:
                send_rj = st.button("📩 Send Rejection Emails to Rejected")
                if send_rj:
                    rj_list = [c for c in candidates if c["status"] == "Rejected"]
                    sent_count = 0
                    for c in rj_list:
                        if send_rejection_email(c["candidate_id"], c["name"], c["email"], job_title):
                            sent_count += 1
                    st.success(f"Rejection notifications processed. Total sent: {sent_count}.")
            with col_e3:
                hr_email_input = st.text_input("HR Summary Email Address", value="hr_manager@example.com")
                send_hr = st.button("📩 Send Screening Report to HR")
                if send_hr:
                    # Generate report first
                    excel_path = generate_excel_report(candidates)
                    if send_hr_summary_email(hr_email_input, job_title, len(candidates), shortlisted_count, excel_path):
                        st.success("Screening summary Excel report emailed to HR successfully!")
                        
            # Export reports panel
            st.subheader("📥 Export Candidate Reports")
            col_ex1, col_ex2, col_ex3 = st.columns(3)
            with col_ex1:
                excel_rep = generate_excel_report(candidates)
                with open(excel_rep, "rb") as f:
                    st.download_button("Download Excel Report (.xlsx)", data=f, file_name="candidate_report.xlsx", mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
            with col_ex2:
                csv_rep = generate_csv_report(candidates)
                with open(csv_rep, "rb") as f:
                    st.download_button("Download CSV Report (.csv)", data=f, file_name="candidate_report.csv", mime="text/csv")
            with col_ex3:
                pdf_rep = generate_pdf_report(candidates, job_title)
                with open(pdf_rep, "rb") as f:
                    st.download_button("Download PDF Executive Summary (.pdf)", data=f, file_name="shortlisted_report.pdf", mime="application/pdf")

# Tab 3: Detailed Profile Inspector
with tab3:
    st.subheader("Detailed Candidate Profile Drill-Down")
    if not candidates:
        st.warning("No candidates screened yet.")
    else:
        selected_insp_name = st.selectbox("Choose Candidate to Inspect Profile", options=[c["name"] for c in candidates])
        inspect_cand_summary = next(c for c in candidates if c["name"] == selected_insp_name)
        
        # Fetch detailed data from DB
        cand = get_candidate_details(inspect_cand_summary["candidate_id"])
        
        if cand:
            c_col1, c_col2 = st.columns([1, 2])
            
            with c_col1:
                st.subheader("👤 Contact Demographics")
                st.write(f"**Name:** {cand.get('name')}")
                st.write(f"**Email:** {cand.get('email')}")
                st.write(f"**Phone:** {cand.get('phone') or 'Not Extracted'}")
                st.write(f"**Location:** {cand.get('location') or 'Not Extracted'}")
                
                # Social Links
                st.write("**Social Profiles:**")
                if cand.get("linkedin"):
                    st.write(f"- [LinkedIn]({cand.get('linkedin')})")
                if cand.get("github"):
                    st.write(f"- [GitHub]({cand.get('github')})")
                if cand.get("portfolio"):
                    st.write(f"- [Portfolio/Website]({cand.get('portfolio')})")
                if not cand.get("linkedin") and not cand.get("github") and not cand.get("portfolio"):
                    st.caption("No social profiles extracted.")
                    
                st.write("---")
                st.subheader("🎯 Screening Metrics")
                
                # Show matching metric breakdowns
                st.metric("Weighted Match Score", f"{inspect_cand_summary['weighted_score']:.1f}%")
                st.metric("TF-IDF Cosine Similarity", f"{inspect_cand_summary['cosine_similarity']:.1f}%")
                st.metric("ML Recommendation", "Suitable (Shortlist)" if inspect_cand_summary["ml_prediction"] == 1 else "Not Suitable (Reject)")
                st.metric("Current Assigned Status", inspect_cand_summary["status"])
                
            with c_col2:
                # Skill badges
                st.subheader("🛠️ Extracted Skills")
                st.write("**Technical Skills:**")
                tech_skills = cand.get("technical_skills", [])
                if tech_skills:
                    st.write(", ".join([f"`{s}`" for s in tech_skills]))
                else:
                    st.caption("No technical skills detected.")
                    
                st.write("**Soft Skills:**")
                soft_skills = cand.get("soft_skills", [])
                if soft_skills:
                    st.write(", ".join([f"`{s}`" for s in soft_skills]))
                else:
                    st.caption("No soft skills detected.")
                    
                st.write("---")
                
                # Work Experience
                st.subheader("💼 Career History")
                st.write(f"**Total Professional Experience:** {cand.get('years_of_experience')} Years")
                roles = cand.get("roles", [])
                if roles:
                    st.write("**Job Roles Detected:**")
                    for r in roles:
                        st.write(f"- {r}")
                else:
                    st.caption("No professional roles listed.")
                    
                st.write("---")
                
                # Education History
                st.subheader("🎓 Education Details")
                edu_hist = cand.get("education", [])
                if edu_hist:
                    for e in edu_hist:
                        st.write(f"- **{e.get('degree') or 'Degree'}** from *{e.get('university') or 'University'}* (Graduation Year: {e.get('graduation_year') or 'N/A'})")
                else:
                    st.caption("No education history extracted.")
                    
            st.write("---")
            with st.expander("📄 View Extracted Original Resume Text"):
                st.text_area("Parsed Text Content", value=cand.get("extracted_text", ""), height=300, disabled=True)

# Tab 4: Analytics & ML performance
with tab4:
    st.subheader("Data Science EDA & Machine Learning Model Panel")
    
    if not candidates:
        st.warning("No candidates screened yet. Analytics not available.")
    else:
        # EDA Visualizations Section
        st.subheader("📊 Candidate Pool Analytics")
        
        col_chart1, col_chart2 = st.columns(2)
        
        with col_chart1:
            # Skill Frequency Chart
            all_t_skills = []
            for c in candidates:
                all_t_skills.extend(c.get("technical_skills", []))
                
            if all_t_skills:
                skill_series = pd.Series(all_t_skills).value_counts().head(10)
                fig, ax = plt.subplots(figsize=(6, 4))
                sns.barplot(x=skill_series.values, y=skill_series.index, ax=ax, palette="Blues_r")
                ax.set_title("Top 10 Most Frequent Technical Skills")
                ax.set_xlabel("Candidate Count")
                st.pyplot(fig)
                plt.close(fig)
            else:
                st.caption("No technical skills to display.")
                
        with col_chart2:
            # Score Distribution Hist
            scores_list = [c["weighted_score"] for c in candidates]
            if scores_list:
                fig, ax = plt.subplots(figsize=(6, 4))
                sns.histplot(scores_list, kde=True, ax=ax, color="#1f497d", bins=8)
                ax.set_title("Candidate Matching Score Distribution")
                ax.set_xlabel("Match Score (%)")
                st.pyplot(fig)
                plt.close(fig)
                
        col_chart3, col_chart4 = st.columns(2)
        with col_chart3:
            # Experience Distribution
            exp_list = [c["years_of_experience"] for c in candidates]
            if exp_list:
                fig, ax = plt.subplots(figsize=(6, 4))
                sns.histplot(exp_list, kde=False, ax=ax, color="#2e7d32", bins=6)
                ax.set_title("Years of Experience Distribution")
                ax.set_xlabel("Years")
                st.pyplot(fig)
                plt.close(fig)
        with col_chart4:
            # Status distribution Pie
            status_series = pd.Series([c["status"] for c in candidates]).value_counts()
            fig, ax = plt.subplots(figsize=(6, 4))
            ax.pie(status_series.values, labels=status_series.index, autopct='%1.1f%%', startangle=90, colors=["#c62828" if x=="Rejected" else "#2e7d32" if x=="Shortlisted" else "#d89b00" for x in status_series.index])
            ax.set_title("Screening Candidate Status Breakdown")
            st.pyplot(fig)
            plt.close(fig)
            
        st.write("---")
        
        # Machine Learning Training Interface
        st.subheader("🤖 Machine Learning Model Management")
        st.write("Train a Random Forest classifier to predict candidate suitability ('Suitable' vs 'Not Suitable') based on score vectors and text similarities. If database records are less than 50, the pipeline will pre-train on synthetic data representing standard hiring choices.")
        
        run_ml_train = st.button("⚙️ Train ML Recommendation Engine")
        
        if run_ml_train:
            # Load candidate results from DB to see if we have enough records
            conn = init_db() # get connection/initialize
            df_actual_list = []
            for c in candidates:
                df_actual_list.append({
                    "skills_score": c["skills_score"],
                    "experience_score": c["experience_score"],
                    "education_score": c["education_score"],
                    "certification_score": c["certification_score"],
                    "cosine_similarity": c["cosine_similarity"],
                    "shortlisted": 1 if c["status"] == "Shortlisted" else 0
                })
            df_actual = pd.DataFrame(df_actual_list)
            
            # Trigger train
            with st.spinner("Re-training model pipeline..."):
                metrics = train_model(df_actual if len(df_actual) >= 50 else None)
                
            st.success("Random Forest Model successfully trained and saved!")
            
            # Display metrics
            m_col1, m_col2, m_col3, m_col4 = st.columns(4)
            m_col1.metric("Accuracy", f"{metrics['accuracy']:.4f}")
            m_col2.metric("Precision", f"{metrics['precision']:.4f}")
            m_col3.metric("Recall", f"{metrics['recall']:.4f}")
            m_col4.metric("F1 Score", f"{metrics['f1_score']:.4f}")
            
            # Confusion matrix
            st.write("**Confusion Matrix:**")
            cm = metrics["confusion_matrix"]
            cm_df = pd.DataFrame(cm, index=["Actual Unsuitable", "Actual Suitable"], columns=["Predicted Unsuitable", "Predicted Suitable"])
            st.table(cm_df)

# Tab 5: Settings & SMTP Config
with tab5:
    st.subheader("System Configuration Settings")
    st.write("Verify environment variables loaded from the `.env` configuration file.")
    
    st.markdown(f"""
    - **Database Path:** `{os.environ.get('DATABASE_PATH', 'database/resume_screener.db')}`
    - **Resumes Storage Directory:** `{RESUMES_DIR}`
    - **Reports Export Directory:** `{REPORTS_DIR}`
    - **SMTP Server:** `{os.environ.get('SMTP_SERVER', 'smtp.gmail.com')}`
    - **SMTP Port:** `{os.environ.get('SMTP_PORT', '587')}`
    - **SENDER_EMAIL:** `{os.environ.get('SENDER_EMAIL', 'your_email@gmail.com')}`
    """)
    st.info("To edit the email configurations or weights, modify the `.env` file in the workspace directory and restart the application.")

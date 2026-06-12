# Automated Resume Screener and Candidate Shortlisting System

An intelligent, production-ready **Resume Screening and Candidate Ranking** software built with Python, NLP (spaCy & NLTK), and Machine Learning (Scikit-Learn). 

The platform automatically extracts contact information, technical skills, career histories, and education details from raw PDF and DOCX files. It matches them against HR requirements using text cosine similarity and a weighted score engine, recommends suitability using a Random Forest Classifier, generates Excel/PDF reports, and automates email notifications.

---

## Key Features

1. **Multi-Format Parsing**: Extracts text from PDFs (`pdfplumber`/`PyPDF2`) and Word documents (`python-docx`).
2. **Advanced NLP Pipeline**: Automates cleaning, stopword filtering, and lemmatization. Extracts candidate name, email, phone, location, LinkedIn/GitHub/Portfolio URLs, skills, years of experience, and degrees.
3. **Hybrid Matching Scorer**: Evaluates candidates based on:
   - Required & Preferred Skill coverage (50%)
   - Years of Experience adequacy (25%)
   - Academic Degree Level (15%)
   - Certification alignment (10%)
   - TF-IDF Vectorization & Cosine Text Similarity
4. **Machine Learning Classifier**: Trains a Random Forest Classifier to recommend candidate suitability ("Suitable" vs "Not Suitable").
5. **Interactive Streamlit Dashboard**: User-friendly GUI for HR managers to configure requirements, search & filter candidate lists, inspect parsed profiles, and view visual analytics (Seaborn/Matplotlib charts).
6. **Robust SQLite Database**: Fully persists parsed candidate details, job requirements, scoring records, and notifications logs.
7. **Report Exports**: Downloads styled candidate records to Excel (`candidate_report.xlsx` with color-coded status backgrounds), CSV, and PDF executive summaries.
8. **SMTP Bulk Notification**: Automates customized HTML notification emails to shortlisted/rejected candidates, and attaches summary sheets for HR teams.
9. **Cold-Start Simulator**: Click a button in the UI to instantly generate 5 realistic candidate resumes (PDF/DOCX) and run the pipeline to see the platform in action.

---

## Folder Structure

```text
resume_screener/
│
├── data/                  # Standard sample resumes & test directories
│   └── sample_resumes/    # Synthesized PDF and DOCX resumes
├── resumes/               # User-uploaded resumes
├── reports/               # Generated PDF, Excel, and CSV candidate exports
├── logs/                  # Application runtime logs (application.log)
├── models/                # Serialized Machine Learning models (random_forest_model.pkl)
├── database/              # SQLite database storage (resume_screener.db)
├── config/                # Environment variables configuration modules
├── src/                   # Python package source code
│   ├── parser/            # PDF/DOCX extractors
│   ├── nlp/               # cleaning, dictionaries, and NER extractors
│   ├── matching/          # text vectorizers and weighted scoring engine
│   ├── ml/                # Scikit-learn pipelines & synthetic generators
│   ├── reports/           # OpenPyXL and ReportLab report designers
│   ├── email/             # SMTP connection managers & email templates
│   ├── database/          # SQLite schema definitions & CRUD controllers
│   └── utils/             # Helper utilities, sample generators, loggers
├── tests/                 # Unit & integration testing suites (pytest)
├── requirements.txt       # Python dependencies
├── README.md              # Software documentation
├── .env                   # Configuration file (SMTP credentials, scoring weights)
└── main.py                # System entrypoint (launches Streamlit dashboard)
```

---

## Installation & Setup

### Prerequisites
- Python 3.11 or higher installed on your system.

### 1. Clone or Copy the Repository
Navigate to the project root directory:
```bash
cd "d:\National Textile University\Rhombix Technologies\Automated Resume Screener"
```

### 2. Set Up a Virtual Environment (Recommended)
Create and activate a virtual environment:
```bash
# Windows PowerShell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

### 3. Install Dependencies
Install all required libraries listed in `requirements.txt`:
```bash
pip install -r requirements.txt
```
*Note: The system programmatically downloads NLTK packages and the spaCy English model (`en_core_web_sm`) during its initial launch.*

### 4. Configure Environment Variables
A `.env` file is generated in the root directory. You can edit it to adjust:
- **Weights**: Customize matching parameters (`WEIGHT_SKILLS`, `WEIGHT_EXPERIENCE`, etc.).
- **SMTP Server**: Add your SMTP email server credentials (e.g. Gmail App Passwords) to send real emails to candidates/HR. If left default, the system runs in **Mock Email Mode** and logs the message text to the console instead.

---

## Running the Application

Launch the Streamlit GUI dashboard:
```bash
streamlit run main.py
```
This command opens the system in your default web browser (usually at `http://localhost:8501`).

### Quick Start Walkthrough:
1. Open the dashboard.
2. In **Tab 1: Dashboard & Upload**, click the button **"Generate & Scrutinize 5 Sample Resumes"**.
3. The system will create 5 resumes representing developers, data scientists, project managers, and architects, write them to disk, parse them, run the matching engine, predict suitability, and save everything to the database.
4. Check **Tab 2: Screening & Rankings** to view candidates ranked by suitability scores. Click on individual rows or export reports to Excel, CSV, or PDF.
5. Check **Tab 3: Candidate Profile Inspector** to inspect full parsed demographics, skills, and original resume texts.
6. Check **Tab 4: Analytics & ML Performance** to view bar graphs, histograms, pie charts, and train/evaluate the Scikit-Learn suitability classifier.

---

## Executing Unit Tests

To run the automated test suite verifying parsing, extraction, scoring, and database operations, run:
```bash
pytest
```
All tests should pass, confirming that components are functioning correctly.

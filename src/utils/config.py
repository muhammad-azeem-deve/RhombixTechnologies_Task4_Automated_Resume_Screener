import os
from pathlib import Path
from dotenv import load_dotenv

# Load env variables
load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent.parent

DATABASE_PATH = BASE_DIR / os.getenv("DATABASE_PATH", "database/resume_screener.db")
RESUMES_DIR = BASE_DIR / os.getenv("RESUMES_DIR", "resumes")
REPORTS_DIR = BASE_DIR / os.getenv("REPORTS_DIR", "reports")
LOGS_DIR = BASE_DIR / os.getenv("LOGS_DIR", "logs")
MODELS_DIR = BASE_DIR / os.getenv("MODELS_DIR", "models")
DATA_DIR = BASE_DIR / "data"

# Create directories if they don't exist
for directory in [DATABASE_PATH.parent, RESUMES_DIR, REPORTS_DIR, LOGS_DIR, MODELS_DIR, DATA_DIR]:
    directory.mkdir(parents=True, exist_ok=True)

# SMTP settings
SMTP_SERVER = os.getenv("SMTP_SERVER", "smtp.gmail.com")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_USERNAME = os.getenv("SMTP_USERNAME", "")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")
SENDER_EMAIL = os.getenv("SENDER_EMAIL", "")

# Weights
WEIGHT_SKILLS = float(os.getenv("WEIGHT_SKILLS", "0.50"))
WEIGHT_EXPERIENCE = float(os.getenv("WEIGHT_EXPERIENCE", "0.25"))
WEIGHT_EDUCATION = float(os.getenv("WEIGHT_EDUCATION", "0.15"))
WEIGHT_CERTIFICATIONS = float(os.getenv("WEIGHT_CERTIFICATIONS", "0.10"))

# Thresholds
SHORTLIST_THRESHOLD = int(os.getenv("SHORTLIST_THRESHOLD", "80"))
REVIEW_THRESHOLD = int(os.getenv("REVIEW_THRESHOLD", "60"))

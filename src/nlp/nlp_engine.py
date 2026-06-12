import re
import nltk
import spacy
from typing import Dict, List, Tuple, Any
from pathlib import Path
from src.utils.logger import get_logger

logger = get_logger("nlp_engine")

# Programmatically verify and download NLTK data
for nltk_pkg in ['punkt', 'stopwords', 'wordnet', 'omw-1.4']:
    try:
        nltk.data.find(f'corpora/{nltk_pkg}' if nltk_pkg in ['stopwords', 'wordnet', 'omw-1.4'] else f'tokenizers/{nltk_pkg}')
    except LookupError:
        logger.info(f"Downloading NLTK package: {nltk_pkg}")
        nltk.download(nltk_pkg, quiet=True)

# Programmatically verify and download spaCy model
try:
    nlp = spacy.load("en_core_web_sm")
except OSError:
    logger.info("Downloading spaCy model 'en_core_web_sm'...")
    import spacy.cli
    spacy.cli.download("en_core_web_sm")
    nlp = spacy.load("en_core_web_sm")

from nltk.corpus import stopwords
from nltk.stem import WordNetLemmatizer
from nltk.tokenize import word_tokenize

# Setup default skill dictionaries
TECHNICAL_SKILLS = [
    "python", "java", "c++", "c#", "sql", "machine learning", "data science", "tensorflow", "pytorch",
    "flutter", "react", "django", "flask", "angular", "node.js", "javascript", "typescript", "html", "css",
    "docker", "kubernetes", "aws", "azure", "gcp", "git", "scikit-learn", "pandas", "numpy", "power bi",
    "tableau", "spark", "hadoop", "spring boot", "php", "ruby", "go", "rust", "scala", "swift", "kotlin"
]

SOFT_SKILLS = [
    "communication", "leadership", "teamwork", "problem solving", "time management", "collaboration",
    "critical thinking", "creativity", "adaptability", "negotiation", "conflict resolution", "work ethic"
]

DEGREE_PATTERNS = [
    r"\bB\.?S\.?\b", r"\bM\.?S\.?\b", r"\bM\.?B\.?A\.?\b", r"\bPh\.?D\.?\b",
    r"\bB\.?Tech\b", r"\bM\.?Tech\b", r"\bBachelor\b", r"\bMaster\b", r"\bPhD\b",
    r"\bB\.?Sc\b", r"\bM\.?Sc\b", r"\bB\.?E\b", r"\bM\.?E\b", r"\bAssociate Degree\b", r"\bDiploma\b"
]

CERTIFICATION_PATTERNS = [
    r"\bPMP\b", r"\bAWS Certified\b", r"\bAWS Solutions Architect\b", r"\bAzure Fundamentals\b",
    r"\bGoogle Cloud Certified\b", r"\bScrum Master\b", r"\bCSM\b", r"\bCCNA\b", r"\bCISSP\b", r"\bITIL\b"
]

def clean_text(text: str) -> str:
    """Preprocess text by lowercasing, tokenizing, removing stopwords and lemmatizing."""
    if not text:
        return ""
    text_lower = text.lower()
    # Tokenize
    tokens = word_tokenize(text_lower)
    # Filter stopwords and punctuation
    stop_words = set(stopwords.words('english'))
    filtered_tokens = [w for w in tokens if w.isalnum() and w not in stop_words]
    # Lemmatize
    lemmatizer = WordNetLemmatizer()
    lemmatized = [lemmatizer.lemmatize(w) for w in filtered_tokens]
    return " ".join(lemmatized)

def extract_name(text: str) -> str:
    """Extract candidate name using NER. Fallback to first line of text."""
    if not text:
        return "Unknown"
        
    doc = nlp(text[:1000]) # Scan first 1000 characters for name
    # Find PERSON entities
    names = [ent.text.strip() for ent in doc.ents if ent.label_ == "PERSON"]
    
    # Filter out common false positives (like skills, universities)
    valid_names = []
    for name in names:
        # Avoid names with digits or too short/long
        if not re.search(r'\d', name) and 3 <= len(name) <= 30 and "\n" not in name:
            valid_names.append(name)
            
    if valid_names:
        return valid_names[0]
        
    # Fallback to the first non-empty line
    lines = [line.strip() for line in text.split("\n") if line.strip()]
    if lines:
        first_line = lines[0]
        # Clean first line a bit and check if it could be a name (length boundary)
        if len(first_line) < 40 and not re.search(r'(resume|curriculum|vitae|email|phone|skills|experience|education)', first_line, re.IGNORECASE):
            return first_line
            
    return "Candidate Name"

def extract_contact_info(text: str) -> Dict[str, str]:
    """Extract Email, Phone, Location, LinkedIn, GitHub and Portfolio."""
    info = {
        "email": "",
        "phone": "",
        "location": "",
        "linkedin": "",
        "github": "",
        "portfolio": ""
    }
    if not text:
        return info
        
    # Email regex
    email_match = re.search(r'[\w\.-]+@[\w\.-]+\.\w+', text)
    if email_match:
        info["email"] = email_match.group(0)
        
    # Phone regex (matches variations: +1234567890, +1 (234) 567-8901, 123-456-7890, etc.)
    phone_match = re.search(r'\b(?:\+\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}\b', text)
    if phone_match:
        info["phone"] = phone_match.group(0)
        
    # Links
    linkedin_match = re.search(r'(linkedin\.com/in/[\w\-]+)', text, re.IGNORECASE)
    if linkedin_match:
        info["linkedin"] = "https://" + linkedin_match.group(0)
        
    github_match = re.search(r'(github\.com/[\w\-]+)', text, re.IGNORECASE)
    if github_match:
        info["github"] = "https://" + github_match.group(0)
        
    # Portfolio (other links that aren't linkedin or github or email domains)
    urls = re.findall(r'(https?://[^\s<>"]+|www\.[^\s<>"]+)', text, re.IGNORECASE)
    for url in urls:
        url_clean = url.lower()
        if "linkedin" not in url_clean and "github" not in url_clean:
            # Simple clean up of trailing punctuation
            url_clean_actual = re.sub(r'[,.\s]+$', '', url)
            if not url_clean_actual.startswith("http"):
                url_clean_actual = "https://" + url_clean_actual
            info["portfolio"] = url_clean_actual
            break
            
    # Location extraction (NER GPE/LOC fallback to common GPE list or Regex)
    doc = nlp(text[:2000]) # Scan first 2000 characters
    locations = [ent.text.strip() for ent in doc.ents if ent.label_ in ["GPE", "LOC"]]
    if locations:
        info["location"] = locations[0]
    else:
        # Regex search for City, State or City, Country
        loc_match = re.search(r'\b[A-Z][a-zA-Z\s]+,\s[A-Z]{2}\b', text) # e.g. Austin, TX
        if loc_match:
            info["location"] = loc_match.group(0)
            
    return info

def extract_skills(text: str) -> Dict[str, List[str]]:
    """Extract technical and soft skills using dictionaries and keyword matching."""
    extracted = {
        "technical": [],
        "soft": []
    }
    if not text:
        return extracted
        
    text_lower = text.lower()
    
    # Extract technical skills
    for skill in TECHNICAL_SKILLS:
        # Use regex to search for skill as a whole word, allowing spaces
        pattern = r'\b' + re.escape(skill) + r'\b'
        if re.search(pattern, text_lower):
            extracted["technical"].append(skill.title())
            
    # Extract soft skills
    for skill in SOFT_SKILLS:
        pattern = r'\b' + re.escape(skill) + r'\b'
        if re.search(pattern, text_lower):
            extracted["soft"].append(skill.title())
            
    return extracted

def extract_experience(text: str) -> Tuple[float, List[str]]:
    """Extract total years of experience and candidate roles."""
    years = 0.0
    roles = []
    if not text:
        return years, roles
        
    # 1. Search for explicit patterns: e.g., "5+ years of experience"
    exp_matches = re.findall(r'(\d+(?:\.\d+)?)\+?\s*years?\s+(?:of\s+)?experience', text, re.IGNORECASE)
    if exp_matches:
        try:
            years = max(float(x) for x in exp_matches)
        except ValueError:
            pass
            
    # 2. Extract date ranges and compute duration (e.g. 2018 - 2021)
    # Pattern to match Year - Year or Year - Present
    date_ranges = re.findall(r'\b(19\d{2}|20\d{2})\s*[-–to]\s*(Present|19\d{2}|20\d{2})\b', text, re.IGNORECASE)
    if date_ranges:
        calculated_years = 0.0
        current_year = 2026 # From system clock: 2026-06-12
        for start, end in date_ranges:
            try:
                start_yr = int(start)
                if end.strip().lower() == "present":
                    end_yr = current_year
                else:
                    end_yr = int(end)
                if end_yr >= start_yr and (end_yr - start_yr) <= 40:
                    calculated_years += (end_yr - start_yr)
            except ValueError:
                continue
        # Use the maximum of calculated years or explicitly stated years
        if calculated_years > years and calculated_years < 45:
            years = calculated_years
            
    # 3. Extract designations/roles (e.g., "Senior Software Engineer", "Data Scientist")
    role_keywords = ["developer", "engineer", "manager", "analyst", "scientist", "consultant", "designer", "architect", "lead", "specialist"]
    lines = text.split("\n")
    for line in lines:
        line_clean = line.strip()
        if len(line_clean) < 80:
            for r_kw in role_keywords:
                # e.g., "Software Engineer" or "Project Manager"
                pattern = r'\b[A-Za-z\s]+' + re.escape(r_kw) + r'\b'
                matches = re.findall(pattern, line_clean, re.IGNORECASE)
                for match in matches:
                    role_candidate = match.strip().title()
                    # Filter out garbage
                    if len(role_candidate) > 5 and not any(x in role_candidate.lower() for x in ["experience", "education", "skill", "university"]):
                        roles.append(role_candidate)
                        
    # Deduplicate roles
    roles = list(dict.fromkeys(roles))[:5] # top 5 unique roles
    
    # Default years of experience if none extracted but we see roles
    if years == 0.0 and len(roles) > 0:
        years = 1.0 # assume entry level/at least 1 year if roles present
        
    return round(years, 1), roles

def extract_education(text: str) -> Dict[str, Any]:
    """Extract education details: Degree, University, Graduation Year, Certifications."""
    edu = {
        "degrees": [],
        "universities": [],
        "grad_years": [],
        "certifications": []
    }
    if not text:
        return edu
        
    # 1. Degrees
    for degree_pat in DEGREE_PATTERNS:
        matches = re.findall(degree_pat, text, re.IGNORECASE)
        for match in matches:
            # Standardize
            match_clean = match.strip().replace(".", "").upper()
            edu["degrees"].append(match_clean)
    edu["degrees"] = list(dict.fromkeys(edu["degrees"]))
    
    # 2. Universities
    doc = nlp(text[:4000])
    orgs = [ent.text.strip() for ent in doc.ents if ent.label_ == "ORG"]
    for org in orgs:
        org_lower = org.lower()
        if "university" in org_lower or "college" in org_lower or "institute" in org_lower or "school" in org_lower:
            org_clean = re.sub(r'\s+', ' ', org).strip()
            if len(org_clean) > 8 and not any(x in org_clean.lower() for x in ["resume", "email", "phone"]):
                edu["universities"].append(org_clean)
                
    # Fallback university regex
    uni_regex = re.findall(r'\b[A-Z][a-zA-Z\s]+ (?:University|College|Institute|School)\b', text)
    edu["universities"].extend(uni_regex)
    edu["universities"] = list(dict.fromkeys(edu["universities"]))[:3] # keep top 3
    
    # 3. Graduation Years
    years = re.findall(r'\b(19[89]\d|20[012]\d)\b', text)
    if years:
        edu["grad_years"] = list(dict.fromkeys([int(y) for y in years]))
        
    # 4. Certifications
    for cert_pat in CERTIFICATION_PATTERNS:
        matches = re.findall(cert_pat, text, re.IGNORECASE)
        for match in matches:
            edu["certifications"].append(match.strip().title())
    edu["certifications"] = list(dict.fromkeys(edu["certifications"]))
    
    return edu

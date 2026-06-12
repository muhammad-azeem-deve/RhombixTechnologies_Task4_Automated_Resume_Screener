from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from src.nlp.nlp_engine import clean_text
from src.utils.config import WEIGHT_SKILLS, WEIGHT_EXPERIENCE, WEIGHT_EDUCATION, WEIGHT_CERTIFICATIONS
from src.utils.logger import get_logger

logger = get_logger("matching_engine")

def compute_cosine_similarity(candidate_text: str, job_text: str) -> float:
    """Compute cosine similarity between cleaned candidate text and cleaned job description."""
    if not candidate_text or not job_text:
        return 0.0
        
    try:
        cleaned_candidate = clean_text(candidate_text)
        cleaned_job = clean_text(job_text)
        
        if not cleaned_candidate or not cleaned_job:
            return 0.0
            
        vectorizer = TfidfVectorizer()
        tfidf_matrix = vectorizer.fit_transform([cleaned_job, cleaned_candidate])
        sim = cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:2])
        return float(sim[0][0])
    except Exception as e:
        logger.error(f"Error computing cosine similarity: {str(e)}")
        return 0.0

def calculate_skills_score(candidate_skills: list[str], required_skills: list[str], preferred_skills: list[str]) -> float:
    """Calculate skill matching score (0-100) based on required and preferred skills."""
    if not required_skills and not preferred_skills:
        return 50.0  # neutral score if no requirements are configured
        
    candidate_skills_lower = [s.lower() for s in candidate_skills]
    
    req_score = 100.0
    if required_skills:
        required_skills_lower = [s.lower() for s in required_skills]
        matched_req = [s for s in required_skills_lower if s in candidate_skills_lower]
        req_score = (len(matched_req) / len(required_skills_lower)) * 100.0
        
    pref_score = 100.0
    if preferred_skills:
        preferred_skills_lower = [s.lower() for s in preferred_skills]
        matched_pref = [s for s in preferred_skills_lower if s in candidate_skills_lower]
        pref_score = (len(matched_pref) / len(preferred_skills_lower)) * 100.0
        
    # Combine (80% required, 20% preferred if both are set)
    if required_skills and preferred_skills:
        return (req_score * 0.8) + (pref_score * 0.2)
    elif required_skills:
        return req_score
    else:
        return pref_score

def calculate_experience_score(candidate_exp: float, min_exp: float) -> float:
    """Calculate experience matching score (0-100)."""
    if min_exp <= 0:
        return 100.0
    if candidate_exp >= min_exp:
        return 100.0
    return (candidate_exp / min_exp) * 100.0

def get_degree_rank(degree: str) -> int:
    """Rank degrees for education comparison."""
    deg = degree.upper().replace(".", "").strip()
    if any(x in deg for x in ["PHD", "PH.D", "DOCTORATE"]):
        return 4
    if any(x in deg for x in ["MS", "M.S", "MASTER", "MTECH", "MSC", "MBA"]):
        return 3
    if any(x in deg for x in ["BS", "B.S", "BACHELOR", "BTECH", "BSC", "BE"]):
        return 2
    if any(x in deg for x in ["ASSOCIATE", "DIPLOMA"]):
        return 1
    return 0

def calculate_education_score(candidate_degrees: list[str], required_education: str) -> float:
    """Calculate education score (0-100) based on highest degree matches."""
    if not required_education or required_education.strip() == "":
        return 100.0
        
    target_rank = get_degree_rank(required_education)
    if target_rank == 0:
        return 100.0 # Unknown target education, give full credit
        
    if not candidate_degrees:
        return 0.0
        
    max_candidate_rank = max((get_degree_rank(d) for d in candidate_degrees), default=0)
    
    if max_candidate_rank >= target_rank:
        return 100.0
    if max_candidate_rank == 0:
        return 30.0 # basic education credit
    return (max_candidate_rank / target_rank) * 100.0

def calculate_certification_score(candidate_certs: list[str], preferred_certs: list[str]) -> float:
    """Calculate certification score (0-100)."""
    if not preferred_certs:
        return 100.0
        
    candidate_certs_lower = [c.lower() for c in candidate_certs]
    preferred_certs_lower = [c.lower() for c in preferred_certs]
    
    matched = [c for c in preferred_certs_lower if any(c in cand_c for cand_c in candidate_certs_lower)]
    
    return (len(matched) / len(preferred_certs_lower)) * 100.0

def match_candidate(
    candidate_data: dict,
    job_requirements: dict,
    raw_resume_text: str,
    raw_job_text: str
) -> dict:
    """
    Run candidate resume through matching calculations.
    Returns scores and matching details.
    """
    req_skills = job_requirements.get("required_skills", [])
    pref_skills = job_requirements.get("preferred_skills", [])
    min_exp = job_requirements.get("min_experience", 0.0)
    edu_req = job_requirements.get("education_requirements", "")
    pref_certs = job_requirements.get("preferred_certifications", [])
    
    # Calculate component scores
    skills_score = calculate_skills_score(candidate_data.get("technical_skills", []) + candidate_data.get("soft_skills", []), req_skills, pref_skills)
    exp_score = calculate_experience_score(candidate_data.get("years_of_experience", 0.0), min_exp)
    edu_score = calculate_education_score(candidate_data.get("degrees", []), edu_req)
    cert_score = calculate_certification_score(candidate_data.get("certifications", []), pref_certs)
    
    cosine_sim = compute_cosine_similarity(raw_resume_text, raw_job_text)
    cosine_sim_score = cosine_sim * 100.0
    
    # Calculate final weighted score
    weighted_score = (
        (skills_score * WEIGHT_SKILLS) +
        (exp_score * WEIGHT_EXPERIENCE) +
        (edu_score * WEIGHT_EDUCATION) +
        (cert_score * WEIGHT_CERTIFICATIONS)
    )
    
    # Cap between 0 and 100
    weighted_score = max(0.0, min(100.0, weighted_score))
    
    # Decide status based on scores (this is a backup simple logic; the ML model will predict as well)
    status = "Rejected"
    from src.utils.config import SHORTLIST_THRESHOLD, REVIEW_THRESHOLD
    if weighted_score >= SHORTLIST_THRESHOLD:
        status = "Shortlisted"
    elif weighted_score >= REVIEW_THRESHOLD:
        status = "Review"
        
    return {
        "skills_score": round(skills_score, 1),
        "experience_score": round(exp_score, 1),
        "education_score": round(edu_score, 1),
        "certification_score": round(cert_score, 1),
        "cosine_similarity": round(cosine_sim_score, 1),
        "weighted_score": round(weighted_score, 1),
        "calculated_status": status
    }

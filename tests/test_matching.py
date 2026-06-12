import pytest
from src.matching.matching_engine import (
    compute_cosine_similarity,
    calculate_skills_score,
    calculate_experience_score,
    calculate_education_score,
    calculate_certification_score,
    match_candidate
)

def test_cosine_similarity():
    cand_text = "Experienced software engineer with deep Python, Django, and SQL skills."
    job_text = "Looking for a software engineer proficient in Python and SQL databases."
    sim = compute_cosine_similarity(cand_text, job_text)
    assert sim > 0.0
    assert sim <= 1.0

def test_skills_score():
    cand_skills = ["Python", "SQL", "Docker", "React"]
    req = ["Python", "SQL"]
    pref = ["AWS", "Docker"]
    score = calculate_skills_score(cand_skills, req, pref)
    # req_score = 100, pref_score = 50. combined = 100 * 0.8 + 50 * 0.2 = 90
    assert score == 90.0

def test_experience_score():
    assert calculate_experience_score(5.0, 3.0) == 100.0
    assert calculate_experience_score(2.0, 4.0) == 50.0

def test_education_score():
    assert calculate_education_score(["BS", "MS"], "BS Computer Science") == 100.0
    assert calculate_education_score(["BS"], "MS Data Science") == (2.0 / 3.0) * 100.0

def test_match_candidate_weighted():
    candidate_data = {
        "technical_skills": ["Python", "SQL"],
        "soft_skills": ["Communication"],
        "years_of_experience": 3.0,
        "degrees": ["BS"],
        "certifications": ["AWS Certified"]
    }
    
    job_requirements = {
        "required_skills": ["Python"],
        "preferred_skills": ["SQL"],
        "min_experience": 3.0,
        "education_requirements": "BS Computer Science",
        "preferred_certifications": ["AWS Certified"]
    }
    
    raw_resume = "John Doe is a Python coder with 3 years of experience. BS CS."
    raw_job = "Python developer with 3 years of experience. BS CS."
    
    match_res = match_candidate(candidate_data, job_requirements, raw_resume, raw_job)
    assert match_res["weighted_score"] >= 0.0
    assert match_res["weighted_score"] <= 100.0
    assert "calculated_status" in match_res

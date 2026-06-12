import pytest
from pathlib import Path
from src.database import db_manager
from src.utils import config

def test_database_operations(tmp_path, monkeypatch):
    # Set config database path to a temp location
    temp_db_file = tmp_path / "test_resume_screener.db"
    monkeypatch.setattr(config, "DATABASE_PATH", temp_db_file)
    monkeypatch.setattr(db_manager, "DATABASE_PATH", temp_db_file)
    
    # 1. Init DB
    db_manager.init_db()
    assert temp_db_file.exists()
    
    # 2. Save Job
    job_reqs = {
        "required_skills": ["Python", "SQL"],
        "preferred_skills": ["AWS"],
        "min_experience": 2.0,
        "education_requirements": "BS",
        "preferred_certifications": []
    }
    job_id = db_manager.save_job_requirements("Software Developer", job_reqs)
    assert job_id > 0
    
    # 3. Save Candidate
    cand_info = {
        "name": "Jane Doe",
        "email": "jane@example.com",
        "phone": "1234567890",
        "location": "Dallas, TX",
        "linkedin": "",
        "github": "",
        "portfolio": "",
        "skills": {"technical": ["Python", "SQL"], "soft": ["Communication"]},
        "experience": {"roles": ["Software Developer"], "years": 3.0},
        "education": {"degrees": ["BS"], "universities": ["Texas Uni"], "grad_years": [2020]}
    }
    cand_id = db_manager.save_candidate_and_extracted_details(cand_info, "Resume text here", "resume.pdf")
    assert cand_id > 0
    
    # 4. Save Screening Result
    scores = {
        "skills_score": 100.0,
        "experience_score": 100.0,
        "education_score": 100.0,
        "certification_score": 100.0,
        "cosine_similarity": 80.0,
        "weighted_score": 90.0,
        "calculated_status": "Shortlisted"
    }
    res_id = db_manager.save_screening_result(cand_id, job_id, scores, 1)
    assert res_id > 0
    
    # 5. Fetch Details
    cand_details = db_manager.get_candidate_details(cand_id)
    assert cand_details["name"] == "Jane Doe"
    assert "Python" in cand_details["technical_skills"]
    assert cand_details["years_of_experience"] == 3.0

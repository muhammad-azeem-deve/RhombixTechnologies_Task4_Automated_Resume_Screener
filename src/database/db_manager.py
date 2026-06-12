import sqlite3
import json
from pathlib import Path
from typing import Dict, List, Any, Tuple
from src.utils.config import DATABASE_PATH
from src.utils.logger import get_logger

logger = get_logger("db_manager")

def get_connection():
    """Create a database connection to the SQLite database."""
    # Ensure parent directory exists
    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row  # Access columns by name
    return conn

def init_db():
    """Initialize the database tables if they do not exist."""
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        # Create Candidates Table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS Candidates (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT,
                phone TEXT,
                location TEXT,
                linkedin TEXT,
                github TEXT,
                portfolio TEXT
            )
        """)
        
        # Create Resumes Table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS Resumes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                candidate_id INTEGER,
                file_path TEXT NOT NULL,
                file_type TEXT NOT NULL,
                extracted_text TEXT,
                FOREIGN KEY (candidate_id) REFERENCES Candidates (id) ON DELETE CASCADE
            )
        """)
        
        # Create Skills Table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS Skills (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                candidate_id INTEGER,
                skill_name TEXT NOT NULL,
                skill_type TEXT NOT NULL, -- 'technical' or 'soft'
                FOREIGN KEY (candidate_id) REFERENCES Candidates (id) ON DELETE CASCADE
            )
        """)
        
        # Create Education Table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS Education (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                candidate_id INTEGER,
                degree TEXT,
                university TEXT,
                graduation_year INTEGER,
                FOREIGN KEY (candidate_id) REFERENCES Candidates (id) ON DELETE CASCADE
            )
        """)
        
        # Create Experience Table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS Experience (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                candidate_id INTEGER,
                role TEXT,
                years REAL,
                FOREIGN KEY (candidate_id) REFERENCES Candidates (id) ON DELETE CASCADE
            )
        """)
        
        # Create JobRequirements Table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS JobRequirements (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                required_skills TEXT, -- JSON array
                preferred_skills TEXT, -- JSON array
                min_experience REAL,
                education_requirements TEXT,
                preferred_certifications TEXT, -- JSON array
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Create ScreeningResults Table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS ScreeningResults (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                candidate_id INTEGER,
                job_id INTEGER,
                skills_score REAL,
                experience_score REAL,
                education_score REAL,
                certification_score REAL,
                cosine_similarity REAL,
                weighted_score REAL,
                ml_prediction INTEGER, -- 1 for Shortlist, 0 otherwise
                status TEXT NOT NULL, -- 'Shortlisted', 'Review', 'Rejected'
                notes TEXT,
                date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (candidate_id) REFERENCES Candidates (id) ON DELETE CASCADE,
                FOREIGN KEY (job_id) REFERENCES JobRequirements (id) ON DELETE CASCADE
            )
        """)
        
        # Create EmailLogs Table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS EmailLogs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                candidate_id INTEGER,
                email_type TEXT NOT NULL, -- 'shortlist', 'rejection', 'hr_summary'
                sent_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                status TEXT NOT NULL, -- 'sent', 'failed'
                FOREIGN KEY (candidate_id) REFERENCES Candidates (id) ON DELETE CASCADE
            )
        """)
        
        conn.commit()
        logger.info("Database initialized successfully.")
    except Exception as e:
        conn.rollback()
        logger.error(f"Failed to initialize database: {str(e)}")
        raise e
    finally:
        conn.close()

def save_candidate_and_extracted_details(
    candidate_info: dict,
    extracted_text: str,
    file_path: str
) -> int:
    """Save candidate demographics, raw resume text, skills, experience, and education."""
    conn = get_connection()
    cursor = conn.cursor()
    candidate_id = None
    
    try:
        # Check if email already exists to prevent duplicate candidate insertion
        email = candidate_info.get("email", "")
        if email:
            cursor.execute("SELECT id FROM Candidates WHERE email = ?", (email,))
            row = cursor.fetchone()
            if row:
                candidate_id = row["id"]
                # Update candidate information
                cursor.execute("""
                    UPDATE Candidates 
                    SET name = ?, phone = ?, location = ?, linkedin = ?, github = ?, portfolio = ?
                    WHERE id = ?
                """, (
                    candidate_info.get("name", "Candidate"),
                    candidate_info.get("phone", ""),
                    candidate_info.get("location", ""),
                    candidate_info.get("linkedin", ""),
                    candidate_info.get("github", ""),
                    candidate_info.get("portfolio", ""),
                    candidate_id
                ))
                
                # Delete existing associated records to re-insert fresh parsed data
                cursor.execute("DELETE FROM Resumes WHERE candidate_id = ?", (candidate_id,))
                cursor.execute("DELETE FROM Skills WHERE candidate_id = ?", (candidate_id,))
                cursor.execute("DELETE FROM Education WHERE candidate_id = ?", (candidate_id,))
                cursor.execute("DELETE FROM Experience WHERE candidate_id = ?", (candidate_id,))
                
        if not candidate_id:
            # Insert Candidate
            cursor.execute("""
                INSERT INTO Candidates (name, email, phone, location, linkedin, github, portfolio)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                candidate_info.get("name", "Candidate"),
                candidate_info.get("email", ""),
                candidate_info.get("phone", ""),
                candidate_info.get("location", ""),
                candidate_info.get("linkedin", ""),
                candidate_info.get("github", ""),
                candidate_info.get("portfolio", "")
            ))
            candidate_id = cursor.lastrowid
            
        # Insert Resume
        file_type = Path(file_path).suffix.replace(".", "").upper()
        cursor.execute("""
            INSERT INTO Resumes (candidate_id, file_path, file_type, extracted_text)
            VALUES (?, ?, ?, ?)
        """, (candidate_id, str(file_path), file_type, extracted_text))
        
        # Insert Skills
        skills = candidate_info.get("skills", {"technical": [], "soft": []})
        for tech_skill in skills.get("technical", []):
            cursor.execute("""
                INSERT INTO Skills (candidate_id, skill_name, skill_type)
                VALUES (?, ?, 'technical')
            """, (candidate_id, tech_skill))
        for soft_skill in skills.get("soft", []):
            cursor.execute("""
                INSERT INTO Skills (candidate_id, skill_name, skill_type)
                VALUES (?, ?, 'soft')
            """, (candidate_id, soft_skill))
            
        # Insert Education
        edu = candidate_info.get("education", {"degrees": [], "universities": [], "grad_years": []})
        degrees = edu.get("degrees", [])
        universities = edu.get("universities", [])
        grad_years = edu.get("grad_years", [])
        
        # Save zip of education details or pad
        length = max(len(degrees), len(universities), len(grad_years))
        for i in range(length):
            deg = degrees[i] if i < len(degrees) else None
            uni = universities[i] if i < len(universities) else None
            yr = grad_years[i] if i < len(grad_years) else None
            cursor.execute("""
                INSERT INTO Education (candidate_id, degree, university, graduation_year)
                VALUES (?, ?, ?, ?)
            """, (candidate_id, deg, uni, yr))
            
        # Insert Experience
        exp = candidate_info.get("experience", {"roles": [], "years": 0.0})
        roles = exp.get("roles", [])
        years = exp.get("years", 0.0)
        if roles:
            for role in roles:
                cursor.execute("""
                    INSERT INTO Experience (candidate_id, role, years)
                    VALUES (?, ?, ?)
                """, (candidate_id, role, years))
        else:
            cursor.execute("""
                INSERT INTO Experience (candidate_id, role, years)
                VALUES (?, NULL, ?)
            """, (candidate_id, years))
            
        conn.commit()
        logger.info(f"Saved candidate data for ID: {candidate_id}")
        return candidate_id
    except Exception as e:
        conn.rollback()
        logger.error(f"Failed to save candidate: {str(e)}")
        raise e
    finally:
        conn.close()

def save_job_requirements(title: str, requirements: dict) -> int:
    """Save a job description and requirements config into the database."""
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            INSERT INTO JobRequirements (title, required_skills, preferred_skills, min_experience, education_requirements, preferred_certifications)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            title,
            json.dumps(requirements.get("required_skills", [])),
            json.dumps(requirements.get("preferred_skills", [])),
            requirements.get("min_experience", 0.0),
            requirements.get("education_requirements", ""),
            json.dumps(requirements.get("preferred_certifications", []))
        ))
        job_id = cursor.lastrowid
        conn.commit()
        logger.info(f"Saved job requirements. ID: {job_id}")
        return job_id
    except Exception as e:
        conn.rollback()
        logger.error(f"Failed to save job requirements: {str(e)}")
        raise e
    finally:
        conn.close()

def save_screening_result(
    candidate_id: int,
    job_id: int,
    scores: dict,
    ml_prediction: int
) -> int:
    """Save resume matching scores, status, and ML prediction."""
    conn = get_connection()
    cursor = conn.cursor()
    try:
        # Check if screening result already exists for candidate and job
        cursor.execute("""
            SELECT id FROM ScreeningResults 
            WHERE candidate_id = ? AND job_id = ?
        """, (candidate_id, job_id))
        row = cursor.fetchone()
        
        if row:
            # Update existing record
            cursor.execute("""
                UPDATE ScreeningResults
                SET skills_score = ?, experience_score = ?, education_score = ?, 
                    certification_score = ?, cosine_similarity = ?, weighted_score = ?, 
                    ml_prediction = ?, status = ?, date = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (
                scores.get("skills_score", 0.0),
                scores.get("experience_score", 0.0),
                scores.get("education_score", 0.0),
                scores.get("certification_score", 0.0),
                scores.get("cosine_similarity", 0.0),
                scores.get("weighted_score", 0.0),
                ml_prediction,
                scores.get("calculated_status", "Rejected"),
                row["id"]
            ))
            res_id = row["id"]
        else:
            # Insert new record
            cursor.execute("""
                INSERT INTO ScreeningResults (
                    candidate_id, job_id, skills_score, experience_score, 
                    education_score, certification_score, cosine_similarity, 
                    weighted_score, ml_prediction, status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                candidate_id,
                job_id,
                scores.get("skills_score", 0.0),
                scores.get("experience_score", 0.0),
                scores.get("education_score", 0.0),
                scores.get("certification_score", 0.0),
                scores.get("cosine_similarity", 0.0),
                scores.get("weighted_score", 0.0),
                ml_prediction,
                scores.get("calculated_status", "Rejected")
            ))
            res_id = cursor.lastrowid
            
        conn.commit()
        logger.info(f"Saved screening result. ID: {res_id}")
        return res_id
    except Exception as e:
        conn.rollback()
        logger.error(f"Failed to save screening result: {str(e)}")
        raise e
    finally:
        conn.close()

def get_latest_job_requirements() -> Dict[str, Any] | None:
    """Retrieve the latest configured job requirements."""
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT * FROM JobRequirements ORDER BY id DESC LIMIT 1")
        row = cursor.fetchone()
        if row:
            res = dict(row)
            res["required_skills"] = json.loads(row["required_skills"])
            res["preferred_skills"] = json.loads(row["preferred_skills"])
            res["preferred_certifications"] = json.loads(row["preferred_certifications"])
            return res
        return None
    except Exception as e:
        logger.error(f"Failed to fetch latest job requirements: {str(e)}")
        return None
    finally:
        conn.close()

def update_candidate_status(candidate_id: int, job_id: int, status: str):
    """Manually update candidate shortlisting status (Shortlisted, Review, Rejected)."""
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            UPDATE ScreeningResults
            SET status = ?
            WHERE candidate_id = ? AND job_id = ?
        """, (status, candidate_id, job_id))
        conn.commit()
        logger.info(f"Updated candidate ID {candidate_id} status to '{status}' for job ID {job_id}.")
    except Exception as e:
        conn.rollback()
        logger.error(f"Failed to update candidate status: {str(e)}")
        raise e
    finally:
        conn.close()

def save_email_log(candidate_id: int, email_type: str, status: str) -> int:
    """Log email notification outputs."""
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            INSERT INTO EmailLogs (candidate_id, email_type, status)
            VALUES (?, ?, ?)
        """, (candidate_id, email_type, status))
        log_id = cursor.lastrowid
        conn.commit()
        return log_id
    except Exception as e:
        conn.rollback()
        logger.error(f"Failed to log email: {str(e)}")
        return -1
    finally:
        conn.close()

def get_candidates_list(job_id: int) -> List[Dict[str, Any]]:
    """Retrieve structured list of all screened candidates for a given job."""
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            SELECT 
                c.id as candidate_id,
                c.name,
                c.email,
                c.phone,
                c.location,
                c.linkedin,
                c.github,
                c.portfolio,
                r.file_path,
                sr.skills_score,
                sr.experience_score,
                sr.education_score,
                sr.certification_score,
                sr.cosine_similarity,
                sr.weighted_score,
                sr.ml_prediction,
                sr.status
            FROM Candidates c
            JOIN ScreeningResults sr ON c.id = sr.candidate_id
            JOIN Resumes r ON c.id = r.candidate_id
            WHERE sr.job_id = ?
            ORDER BY sr.weighted_score DESC
        """, (job_id,))
        rows = cursor.fetchall()
        
        candidates = []
        for row in rows:
            candidate_dict = dict(row)
            
            # Fetch Candidate Skills
            cursor.execute("SELECT skill_name, skill_type FROM Skills WHERE candidate_id = ?", (row["candidate_id"],))
            skills_rows = cursor.fetchall()
            tech_skills = [s["skill_name"] for s in skills_rows if s["skill_type"] == "technical"]
            soft_skills = [s["skill_name"] for s in skills_rows if s["skill_type"] == "soft"]
            candidate_dict["technical_skills"] = tech_skills
            candidate_dict["soft_skills"] = soft_skills
            
            # Fetch Education Details
            cursor.execute("SELECT degree, university, graduation_year FROM Education WHERE candidate_id = ?", (row["candidate_id"],))
            edu_rows = cursor.fetchall()
            candidate_dict["education"] = [dict(e) for e in edu_rows]
            
            # Fetch Experience details
            cursor.execute("SELECT role, years FROM Experience WHERE candidate_id = ?", (row["candidate_id"],))
            exp_rows = cursor.fetchall()
            candidate_dict["roles"] = list(dict.fromkeys([e["role"] for e in exp_rows if e["role"]]))
            candidate_dict["years_of_experience"] = exp_rows[0]["years"] if exp_rows else 0.0
            
            candidates.append(candidate_dict)
            
        return candidates
    except Exception as e:
        logger.error(f"Failed to fetch candidates list: {str(e)}")
        return []
    finally:
        conn.close()

def get_candidate_details(candidate_id: int) -> Dict[str, Any] | None:
    """Retrieve full parsed data of an individual candidate by ID."""
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT * FROM Candidates WHERE id = ?", (candidate_id,))
        c_row = cursor.fetchone()
        if not c_row:
            return None
            
        candidate = dict(c_row)
        
        # Fetch Resume
        cursor.execute("SELECT file_path, file_type, extracted_text FROM Resumes WHERE candidate_id = ?", (candidate_id,))
        r_row = cursor.fetchone()
        if r_row:
            candidate["file_path"] = r_row["file_path"]
            candidate["file_type"] = r_row["file_type"]
            candidate["extracted_text"] = r_row["extracted_text"]
            
        # Fetch Skills
        cursor.execute("SELECT skill_name, skill_type FROM Skills WHERE candidate_id = ?", (candidate_id,))
        skills = cursor.fetchall()
        candidate["technical_skills"] = [s["skill_name"] for s in skills if s["skill_type"] == "technical"]
        candidate["soft_skills"] = [s["skill_name"] for s in skills if s["skill_type"] == "soft"]
        
        # Fetch Education
        cursor.execute("SELECT degree, university, graduation_year FROM Education WHERE candidate_id = ?", (candidate_id,))
        edu = cursor.fetchall()
        candidate["education"] = [dict(e) for e in edu]
        candidate["degrees"] = list(dict.fromkeys([e["degree"] for e in edu if e["degree"]]))
        candidate["universities"] = list(dict.fromkeys([e["university"] for e in edu if e["university"]]))
        candidate["grad_years"] = list(dict.fromkeys([e["graduation_year"] for e in edu if e["graduation_year"]]))
        
        # Fetch Experience
        cursor.execute("SELECT role, years FROM Experience WHERE candidate_id = ?", (candidate_id,))
        exp = cursor.fetchall()
        candidate["roles"] = list(dict.fromkeys([e["role"] for e in exp if e["role"]]))
        candidate["years_of_experience"] = exp[0]["years"] if exp else 0.0
        
        return candidate
    except Exception as e:
        logger.error(f"Failed to fetch candidate details: {str(e)}")
        return None
    finally:
        conn.close()

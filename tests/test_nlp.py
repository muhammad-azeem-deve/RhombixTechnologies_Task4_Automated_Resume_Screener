import pytest
from src.nlp.nlp_engine import clean_text, extract_contact_info, extract_skills, extract_experience, extract_education

def test_clean_text():
    text = "The Python programming language is wonderful."
    cleaned = clean_text(text)
    assert "python" in cleaned
    assert "programming" in cleaned
    assert "language" in cleaned
    assert "the" not in cleaned

def test_extract_contact_info():
    sample_text = """
    John Doe
    Email: john.doe@example.com
    Phone: (512) 555-0199
    Austin, TX
    LinkedIn: linkedin.com/in/johndoe
    GitHub: github.com/johndoe
    Portfolio: www.johndoe.com
    """
    contacts = extract_contact_info(sample_text)
    assert contacts["email"] == "john.doe@example.com"
    assert "512" in contacts["phone"]
    assert "johndoe" in contacts["linkedin"]
    assert "johndoe" in contacts["github"]
    assert "johndoe.com" in contacts["portfolio"]

def test_extract_skills():
    sample_text = "I have experience with Python, Machine Learning, SQL, and Docker, and I excel in Teamwork."
    skills = extract_skills(sample_text)
    assert "Python" in skills["technical"]
    assert any("SQL" in s.upper() for s in skills["technical"])
    assert "Machine Learning" in skills["technical"]
    assert "Teamwork" in skills["soft"]

def test_extract_experience():
    sample_text = "Experienced Software Developer with 5+ years of experience. Worked as a Data Scientist from 2018 to 2021."
    years, roles = extract_experience(sample_text)
    assert years >= 3.0
    assert any("Developer" in r or "Scientist" in r for r in roles)

def test_extract_education():
    sample_text = "Graduated with a BS in Computer Science from Stanford University in 2020. AWS Solutions Architect."
    edu = extract_education(sample_text)
    assert any("BS" in d for d in edu["degrees"])
    assert any("STANFORD" in u.upper() for u in edu["universities"])
    assert 2020 in edu["grad_years"]

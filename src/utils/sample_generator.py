import os
from pathlib import Path
from docx import Document
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from src.utils.config import DATA_DIR
from src.utils.logger import get_logger

logger = get_logger("sample_generator")

def generate_pdf_resume(file_path: Path, content: dict):
    """Generate a clean resume PDF using ReportLab canvas."""
    c = canvas.Canvas(str(file_path), pagesize=letter)
    width, height = letter
    
    # Simple typography positions
    y = height - 50
    
    # Header
    c.setFont("Helvetica-Bold", 20)
    c.drawString(50, y, content["name"])
    y -= 25
    
    c.setFont("Helvetica", 10)
    contact_info = f"Email: {content['email']} | Phone: {content['phone']} | Location: {content['location']}"
    c.drawString(50, y, contact_info)
    y -= 15
    
    links = f"LinkedIn: {content['linkedin']} | GitHub: {content['github']}"
    c.drawString(50, y, links)
    y -= 30
    
    # Education
    c.setFont("Helvetica-Bold", 14)
    c.drawString(50, y, "Education")
    y -= 5
    c.line(50, y, width - 50, y)
    y -= 20
    
    c.setFont("Helvetica", 11)
    for edu in content["education"]:
        c.drawString(50, y, f"{edu['degree']} - {edu['university']} (Graduation: {edu['year']})")
        y -= 15
    y -= 15
    
    # Experience
    c.setFont("Helvetica-Bold", 14)
    c.drawString(50, y, "Professional Experience")
    y -= 5
    c.line(50, y, width - 50, y)
    y -= 20
    
    c.setFont("Helvetica", 11)
    for exp in content["experience"]:
        c.drawString(50, y, f"{exp['role']} - {exp['company']} ({exp['duration']})")
        y -= 15
        c.setFont("Helvetica-Oblique", 10)
        c.drawString(60, y, exp["description"])
        y -= 20
        c.setFont("Helvetica", 11)
    y -= 10
    
    # Skills
    c.setFont("Helvetica-Bold", 14)
    c.drawString(50, y, "Technical & Soft Skills")
    y -= 5
    c.line(50, y, width - 50, y)
    y -= 20
    
    c.setFont("Helvetica", 11)
    c.drawString(50, y, f"Technical: {', '.join(content['skills_tech'])}")
    y -= 15
    c.drawString(50, y, f"Soft Skills: {', '.join(content['skills_soft'])}")
    y -= 25
    
    # Certifications
    if content.get("certifications"):
        c.setFont("Helvetica-Bold", 14)
        c.drawString(50, y, "Certifications")
        y -= 5
        c.line(50, y, width - 50, y)
        y -= 20
        c.setFont("Helvetica", 11)
        c.drawString(50, y, ", ".join(content["certifications"]))
        
    c.save()
    logger.info(f"Generated sample PDF resume at {file_path}")

def generate_docx_resume(file_path: Path, content: dict):
    """Generate a clean resume Word Document using python-docx."""
    doc = Document()
    
    # Header
    doc.add_heading(content["name"], 0)
    
    # Contact
    contact_p = doc.add_paragraph()
    contact_p.add_run(f"Email: {content['email']} | Phone: {content['phone']} | Location: {content['location']}\n")
    contact_p.add_run(f"LinkedIn: {content['linkedin']} | GitHub: {content['github']}")
    
    # Education
    doc.add_heading("Education", level=1)
    for edu in content["education"]:
        doc.add_paragraph(f"{edu['degree']} - {edu['university']} (Grad: {edu['year']})")
        
    # Experience
    doc.add_heading("Experience", level=1)
    for exp in content["experience"]:
        p = doc.add_paragraph()
        p.add_run(f"{exp['role']} at {exp['company']} ({exp['duration']})\n").bold = True
        p.add_run(exp["description"])
        
    # Skills
    doc.add_heading("Skills", level=1)
    doc.add_paragraph(f"Technical Skills: {', '.join(content['skills_tech'])}")
    doc.add_paragraph(f"Soft Skills: {', '.join(content['skills_soft'])}")
    
    # Certifications
    if content.get("certifications"):
        doc.add_heading("Certifications", level=1)
        doc.add_paragraph(", ".join(content["certifications"]))
        
    doc.save(file_path)
    logger.info(f"Generated sample DOCX resume at {file_path}")

def generate_all_samples():
    """Generate standard resume datasets for quick setup."""
    sample_dir = DATA_DIR / "sample_resumes"
    sample_dir.mkdir(parents=True, exist_ok=True)
    
    candidates_data = [
        {
            "name": "John Doe",
            "email": "johndoe@example.com",
            "phone": "512-555-0199",
            "location": "Austin, TX",
            "linkedin": "linkedin.com/in/johndoe",
            "github": "github.com/johndoe",
            "education": [{"degree": "BS Computer Science", "university": "University of Texas", "year": 2021}],
            "experience": [
                {
                    "role": "Software Developer",
                    "company": "Tech Corp",
                    "duration": "2021 - Present",
                    "description": "Developing robust applications using Python, Django, SQL, and Docker. 5 years of experience in coding."
                }
            ],
            "skills_tech": ["Python", "Django", "SQL", "Docker", "Git", "HTML", "CSS"],
            "skills_soft": ["Communication", "Teamwork", "Problem Solving"],
            "certifications": ["AWS Certified", "PMP"],
            "format": "pdf"
        },
        {
            "name": "Jane Smith",
            "email": "janesmith@example.com",
            "phone": "415-555-0188",
            "location": "San Francisco, CA",
            "linkedin": "linkedin.com/in/janesmith",
            "github": "github.com/janesmith",
            "education": [{"degree": "MS Data Science", "university": "Stanford University", "year": 2023}],
            "experience": [
                {
                    "role": "Data Scientist",
                    "company": "AI Labs",
                    "duration": "2023 - Present",
                    "description": "Trained machine learning models. Extensively used Python, PyTorch, Scikit-Learn, Pandas, NumPy. 3 years of experience."
                }
            ],
            "skills_tech": ["Python", "Machine Learning", "TensorFlow", "PyTorch", "Scikit-Learn", "Pandas", "NumPy"],
            "skills_soft": ["Critical Thinking", "Creativity", "Time Management"],
            "certifications": ["Google Cloud Certified"],
            "format": "docx"
        },
        {
            "name": "Bob Johnson",
            "email": "bobjohnson@example.com",
            "phone": "617-555-0177",
            "location": "Boston, MA",
            "linkedin": "linkedin.com/in/bobjohnson",
            "github": "github.com/bobjohnson",
            "education": [{"degree": "BS Information Technology", "university": "Boston University", "year": 2025}],
            "experience": [
                {
                    "role": "Junior Engineer",
                    "company": "Startup Hub",
                    "duration": "2025 - Present",
                    "description": "Maintained front-end services. 1 year of experience with JavaScript, HTML, CSS, React, and Java."
                }
            ],
            "skills_tech": ["Java", "JavaScript", "React", "HTML", "CSS", "Git"],
            "skills_soft": ["Teamwork", "Adaptability"],
            "certifications": [],
            "format": "pdf"
        },
        {
            "name": "Alice Brown",
            "email": "alicebrown@example.com",
            "phone": "206-555-0166",
            "location": "Seattle, WA",
            "linkedin": "linkedin.com/in/alicebrown",
            "github": "github.com/alicebrown",
            "education": [{"degree": "MBA Business Administration", "university": "University of Washington", "year": 2018}],
            "experience": [
                {
                    "role": "Project Manager",
                    "company": "Cloud Systems",
                    "duration": "2018 - Present",
                    "description": "Led agile software development projects. Managed budgets. 8 years of experience. Certified Scrum Master."
                }
            ],
            "skills_tech": ["Git", "AWS", "Power BI", "Tableau"],
            "skills_soft": ["Leadership", "Communication", "Collaboration", "Negotiation"],
            "certifications": ["PMP", "Scrum Master"],
            "format": "docx"
        },
        {
            "name": "Charlie Green",
            "email": "charliegreen@example.com",
            "phone": "212-555-0155",
            "location": "New York, NY",
            "linkedin": "linkedin.com/in/charliegreen",
            "github": "github.com/charliegreen",
            "education": [{"degree": "PhD Computer Science", "university": "Columbia University", "year": 2014}],
            "experience": [
                {
                    "role": "Principal Architect",
                    "company": "Global Tech",
                    "duration": "2014 - Present",
                    "description": "Architected cloud infrastructure. Over 12 years of professional experience in Java, Go, Rust, Kubernetes, Docker, and AWS."
                }
            ],
            "skills_tech": ["Java", "Go", "Rust", "Kubernetes", "Docker", "AWS", "Azure"],
            "skills_soft": ["Leadership", "Critical Thinking", "Problem Solving"],
            "certifications": ["AWS Solutions Architect", "CISSP"],
            "format": "pdf"
        }
    ]
    
    generated_files = []
    for candidate in candidates_data:
        file_name = f"{candidate['name'].replace(' ', '_')}_Resume.{candidate['format']}"
        file_path = sample_dir / file_name
        
        if candidate['format'] == "pdf":
            generate_pdf_resume(file_path, candidate)
        else:
            generate_docx_resume(file_path, candidate)
            
        generated_files.append(file_path)
        
    return generated_files

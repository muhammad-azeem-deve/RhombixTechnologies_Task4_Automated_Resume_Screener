import os
import csv
import pandas as pd
from pathlib import Path
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from src.utils.config import REPORTS_DIR
from src.utils.logger import get_logger

logger = get_logger("report_generator")

def generate_excel_report(candidates: list[dict], file_path: str = None) -> str:
    """
    Generate a styled Excel report of screened candidates using openpyxl.
    """
    if file_path is None:
        file_path = REPORTS_DIR / "candidate_report.xlsx"
        
    wb = Workbook()
    ws = wb.active
    ws.title = "Screening Report"
    
    # Enable grid lines
    ws.views.sheetView[0].showGridLines = True
    
    # Headers
    headers = ["Name", "Email", "Phone", "Location", "Skills", "Years of Exp", "Highest Degree", "Match Score", "ML Recommendation", "Status"]
    ws.append(headers)
    
    # Styling variables
    header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
    header_fill = PatternFill(start_color="1F497D", end_color="1F497D", fill_type="solid") # Dark Blue
    align_center = Alignment(horizontal="center", vertical="center")
    align_left = Alignment(horizontal="left", vertical="center")
    
    # Thin borders
    thin_border = Border(
        left=Side(style='thin', color='D3D3D3'),
        right=Side(style='thin', color='D3D3D3'),
        top=Side(style='thin', color='D3D3D3'),
        bottom=Side(style='thin', color='D3D3D3')
    )
    
    # Format header row
    for col_num in range(1, len(headers) + 1):
        cell = ws.cell(row=1, column=col_num)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = align_center
        cell.border = thin_border
        
    # Add candidate data
    status_colors = {
        "Shortlisted": "E2EFDA", # Light Green
        "Review": "FFF2CC",      # Light Yellow
        "Rejected": "FCE4D6"     # Light Red
    }
    
    for candidate in candidates:
        name = candidate.get("name", "")
        email = candidate.get("email", "")
        phone = candidate.get("phone", "")
        location = candidate.get("location", "")
        
        # Combine skills
        skills = ", ".join(candidate.get("technical_skills", [])[:8]) # limit to top 8 skills
        
        years_exp = candidate.get("years_of_experience", 0.0)
        
        # Determine highest degree
        edu = candidate.get("education", [])
        highest_degree = ""
        if edu:
            degrees = [e.get("degree") for e in edu if e.get("degree")]
            highest_degree = degrees[0] if degrees else ""
            
        score = candidate.get("weighted_score", 0.0)
        ml_rec = "Suitable" if candidate.get("ml_prediction", 0) == 1 else "Not Suitable"
        status = candidate.get("status", "Review")
        
        row_data = [name, email, phone, location, skills, years_exp, highest_degree, score, ml_rec, status]
        ws.append(row_data)
        
        # Format current row
        row_idx = ws.max_row
        
        # Apply borders and align
        for col_idx in range(1, len(row_data) + 1):
            cell = ws.cell(row=row_idx, column=col_idx)
            cell.border = thin_border
            cell.font = Font(name="Calibri", size=10)
            
            # Alignments
            if col_idx in [6, 8, 9, 10]: # Exp, Score, ML, Status
                cell.alignment = align_center
            else:
                cell.alignment = align_left
                
            # Score formatting
            if col_idx == 8:
                cell.number_format = '0.0"%"'
                
            # Status background coloring
            if col_idx == 10 and status in status_colors:
                cell.fill = PatternFill(start_color=status_colors[status], end_color=status_colors[status], fill_type="solid")
                cell.font = Font(name="Calibri", size=10, bold=True)
                
    # Auto-adjust column widths
    for col in ws.columns:
        max_len = 0
        col_letter = col[0].column_letter
        for cell in col:
            val_str = str(cell.value or '')
            if cell.row == 1:
                val_str = val_str + "   "  # add padding for headers
            if len(val_str) > max_len:
                max_len = len(val_str)
        ws.column_dimensions[col_letter].width = min(max(max_len + 3, 10), 45)
        
    wb.save(file_path)
    logger.info(f"Excel report saved at: {file_path}")
    return str(file_path)

def generate_csv_report(candidates: list[dict], file_path: str = None) -> str:
    """Generate a clean CSV report of candidates."""
    if file_path is None:
        file_path = REPORTS_DIR / "candidate_report.csv"
        
    data = []
    for c in candidates:
        edu = c.get("education", [])
        deg = edu[0].get("degree", "") if edu else ""
        data.append({
            "Name": c.get("name", ""),
            "Email": c.get("email", ""),
            "Phone": c.get("phone", ""),
            "Location": c.get("location", ""),
            "Skills": ", ".join(c.get("technical_skills", [])),
            "Years of Exp": c.get("years_of_experience", 0.0),
            "Highest Degree": deg,
            "Match Score": c.get("weighted_score", 0.0),
            "ML Prediction": "Suitable" if c.get("ml_prediction", 0) == 1 else "Not Suitable",
            "Status": c.get("status", "Review")
        })
        
    df = pd.DataFrame(data)
    df.to_csv(file_path, index=False)
    logger.info(f"CSV report saved at: {file_path}")
    return str(file_path)

def generate_pdf_report(candidates: list[dict], job_title: str, file_path: str = None) -> str:
    """
    Generate a professional PDF report summarizing shortlisted candidates using ReportLab.
    """
    if file_path is None:
        file_path = REPORTS_DIR / "shortlisted_candidates_report.pdf"
        
    doc = SimpleDocTemplate(
        str(file_path),
        pagesize=letter,
        rightMargin=40, leftMargin=40,
        topMargin=40, bottomMargin=40
    )
    
    styles = getSampleStyleSheet()
    
    # Custom Styles
    title_style = ParagraphStyle(
        'DocTitle',
        parent=styles['Heading1'],
        fontName='Helvetica-Bold',
        fontSize=24,
        textColor=colors.HexColor('#1F497D'),
        spaceAfter=15
    )
    subtitle_style = ParagraphStyle(
        'DocSubtitle',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=12,
        textColor=colors.HexColor('#555555'),
        spaceAfter=30
    )
    section_heading = ParagraphStyle(
        'SectionHeading',
        parent=styles['Heading2'],
        fontName='Helvetica-Bold',
        fontSize=14,
        textColor=colors.HexColor('#1F497D'),
        spaceBefore=15,
        spaceAfter=10
    )
    body_style = ParagraphStyle(
        'BodyTextCustom',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=10,
        leading=14,
        textColor=colors.HexColor('#333333')
    )
    
    story = []
    
    # Title & Subtitle
    story.append(Paragraph("Resume Screening Report", title_style))
    story.append(Paragraph(f"Job Role: {job_title} | Generated Date: 2026-06-12", subtitle_style))
    story.append(Spacer(1, 10))
    
    # Summary Statistics
    total = len(candidates)
    shortlisted = sum(1 for c in candidates if c.get("status") == "Shortlisted")
    review = sum(1 for c in candidates if c.get("status") == "Review")
    rejected = sum(1 for c in candidates if c.get("status") == "Rejected")
    
    story.append(Paragraph("Executive Summary", section_heading))
    summary_text = f"An automated analysis was conducted on a pool of <b>{total}</b> applicants. Out of these, <b>{shortlisted}</b> candidates met the threshold to be shortlisted for interview, <b>{review}</b> candidates require additional manual review, and <b>{rejected}</b> candidates were rejected."
    story.append(Paragraph(summary_text, body_style))
    story.append(Spacer(1, 15))
    
    # List of Shortlisted Candidates
    story.append(Paragraph("Shortlisted Candidates Details", section_heading))
    
    table_data = [["Name", "Email", "Exp (Yrs)", "Highest Degree", "Score"]]
    shortlisted_list = [c for c in candidates if c.get("status") == "Shortlisted"]
    
    for c in shortlisted_list:
        edu = c.get("education", [])
        deg = edu[0].get("degree", "") if edu else ""
        row = [
            c.get("name", "Unknown"),
            c.get("email", ""),
            str(c.get("years_of_experience", 0.0)),
            deg,
            f"{c.get('weighted_score', 0.0):.1f}%"
        ]
        table_data.append(row)
        
    if len(table_data) > 1:
        t = Table(table_data, colWidths=[130, 180, 60, 100, 60])
        t.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#1F497D')),
            ('TEXTCOLOR', (0,0), (-1,0), colors.white),
            ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
            ('FONTSIZE', (0,0), (-1,0), 10),
            ('BOTTOMPADDING', (0,0), (-1,0), 8),
            ('BACKGROUND', (0,1), (-1,-1), colors.HexColor('#F5F5F5')),
            ('ALIGN', (0,0), (-1,-1), 'LEFT'),
            ('ALIGN', (2,0), (2,-1), 'CENTER'),
            ('ALIGN', (4,0), (4,-1), 'CENTER'),
            ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#D3D3D3')),
            ('FONTNAME', (0,1), (-1,-1), 'Helvetica'),
            ('FONTSIZE', (0,1), (-1,-1), 9),
            ('TOPPADDING', (0,1), (-1,-1), 6),
            ('BOTTOMPADDING', (0,1), (-1,-1), 6),
        ]))
        story.append(t)
    else:
        story.append(Paragraph("No candidates were shortlisted under the current configuration.", body_style))
        
    doc.build(story)
    logger.info(f"PDF report saved at: {file_path}")
    return str(file_path)

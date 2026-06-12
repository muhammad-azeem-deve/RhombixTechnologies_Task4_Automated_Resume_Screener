import os
from pathlib import Path
import pdfplumber
import PyPDF2
from docx import Document
from src.utils.logger import get_logger

logger = get_logger("resume_parser")

class ParserError(Exception):
    """Custom exception for resume parsing issues."""
    pass

def extract_text_from_pdf(file_path: Path) -> str:
    """Extract text from a PDF file using pdfplumber with PyPDF2 fallback."""
    text = ""
    try:
        # Try pdfplumber
        with pdfplumber.open(file_path) as pdf:
            pages_text = []
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    pages_text.append(page_text)
            text = "\n".join(pages_text).strip()
            
        # Fallback to PyPDF2 if pdfplumber returned empty text
        if not text:
            logger.info(f"pdfplumber extracted no text from {file_path.name}. Falling back to PyPDF2.")
            with open(file_path, "rb") as f:
                reader = PyPDF2.PdfReader(f)
                pages_text = []
                for page in reader.pages:
                    page_text = page.extract_text()
                    if page_text:
                        pages_text.append(page_text)
                text = "\n".join(pages_text).strip()
    except Exception as e:
        logger.error(f"Error reading PDF {file_path.name}: {str(e)}")
        raise ParserError(f"Failed to read PDF file: {str(e)}")
        
    return text

def extract_text_from_docx(file_path: Path) -> str:
    """Extract text from a DOCX file using python-docx."""
    try:
        doc = Document(file_path)
        paragraphs = [p.text for p in doc.paragraphs if p.text]
        # Also extract table text if present
        table_text = []
        for table in doc.tables:
            for row in table.rows:
                for cell in row.cells:
                    if cell.text.strip():
                        table_text.append(cell.text.strip())
        
        full_text = "\n".join(paragraphs + table_text).strip()
        return full_text
    except Exception as e:
        logger.error(f"Error reading DOCX {file_path.name}: {str(e)}")
        raise ParserError(f"Failed to read DOCX file: {str(e)}")

def extract_text(file_path: str | Path) -> str:
    """Extract text from PDF or DOCX file, handling formats and errors gracefully."""
    path = Path(file_path)
    
    if not path.exists():
        logger.error(f"File not found: {path}")
        return ""
        
    if path.stat().st_size == 0:
        logger.warning(f"Empty file ignored: {path.name}")
        return ""
        
    suffix = path.suffix.lower()
    
    try:
        if suffix == ".pdf":
            text = extract_text_from_pdf(path)
        elif suffix == ".docx":
            text = extract_text_from_docx(path)
        else:
            logger.warning(f"Unsupported file format for file: {path.name}")
            return ""
            
        if not text.strip():
            logger.warning(f"No text content could be extracted from {path.name}")
            return ""
            
        logger.info(f"Successfully extracted {len(text)} characters from {path.name}")
        return text
    except ParserError as pe:
        logger.error(f"Parsing failed for {path.name}: {str(pe)}")
        return ""
    except Exception as e:
        logger.error(f"Unexpected error parsing {path.name}: {str(e)}")
        return ""

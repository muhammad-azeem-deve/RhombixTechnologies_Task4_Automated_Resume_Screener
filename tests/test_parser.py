import pytest
from pathlib import Path
from src.parser.resume_parser import extract_text

def test_extract_text_nonexistent_file():
    """Test parsing a file that doesn't exist."""
    text = extract_text("nonexistent_resume.pdf")
    assert text == ""

def test_extract_text_unsupported_format(tmp_path):
    """Test parsing an unsupported file type."""
    temp_file = tmp_path / "resume.txt"
    temp_file.write_text("This is some resume text.")
    text = extract_text(temp_file)
    assert text == ""

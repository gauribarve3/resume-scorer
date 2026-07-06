import pytest
from unittest.mock import MagicMock, patch
from backend.app.core.schemas import ResumeData, JobDescription
from backend.app.services.parser import ResumeParser, clean_bullet_text, split_into_sentences

def test_clean_bullet_text():
    assert clean_bullet_text("• Worked on python") == "Worked on python"
    assert clean_bullet_text("- Worked on python") == "Worked on python"
    assert clean_bullet_text("   *   Worked on python  ") == "Worked on python"
    assert clean_bullet_text("Regular text") == "Regular text"
    assert clean_bullet_text("") == ""

def test_split_into_sentences():
    text = "Developed a web app. Optimized SQL queries by 40%. Delivered project on time!"
    sentences = split_into_sentences(text)
    assert len(sentences) == 3
    assert sentences[0] == "Developed a web app."
    assert sentences[1] == "Optimized SQL queries by 40%."
    assert sentences[2] == "Delivered project on time!"

    assert split_into_sentences("") == []

def test_identify_section_header():
    assert ResumeParser.identify_section_header("Experience") == "experience"
    assert ResumeParser.identify_section_header("WORK EXPERIENCE:") == "experience"
    assert ResumeParser.identify_section_header("Technical Skills") == "skills"
    assert ResumeParser.identify_section_header("Education") == "education"
    assert ResumeParser.identify_section_header("Not A Header sentence") is None
    # Too long to be a header
    assert ResumeParser.identify_section_header("Experience in building large scale distributed web applications") is None

def test_segment_sections():
    raw_text = """
John Doe
Email: john@example.com

Summary
Passionate engineer with experience in cloud.

Experience
• Developed ResumeXray robustness tool.
• Improved speed by 50% using scikit-learn.

Education
• BS in Computer Science - Stanford University
"""
    sections = ResumeParser.segment_sections(raw_text)
    
    # We should have Contact & Info, Professional Summary, Work Experience, Education
    section_titles = [s.title for s in sections]
    assert "Contact & Info" in section_titles
    assert "Professional Summary" in section_titles
    assert "Work Experience" in section_titles
    assert "Education" in section_titles

    # Verify content in Work Experience
    exp_section = next(s for s in sections if s.title == "Work Experience")
    assert len(exp_section.content) == 2
    assert exp_section.content[0] == "Developed ResumeXray robustness tool."
    assert exp_section.content[1] == "Improved speed by 50% using scikit-learn."

def test_parse_job_description():
    jd_text = "Looking for a Software Engineer. Must know Python. Experience with machine learning is a plus."
    jd = ResumeParser.parse_job_description(jd_text)
    
    assert jd.raw_text == jd_text
    assert len(jd.requirements) == 3
    assert jd.requirements[0] == "Looking for a Software Engineer."
    assert jd.requirements[1] == "Must know Python."
    assert jd.requirements[2] == "Experience with machine learning is a plus."

@patch("pdfplumber.open")
def test_extract_text_from_pdf(mock_pdf_open):
    # Mock the pdfplumber page extraction structure
    mock_pdf = MagicMock()
    mock_page_1 = MagicMock()
    mock_page_1.extract_text.return_value = "Page 1 Content"
    mock_page_2 = MagicMock()
    mock_page_2.extract_text.return_value = "Page 2 Content"
    
    mock_pdf.pages = [mock_page_1, mock_page_2]
    mock_pdf_open.return_value.__enter__.return_value = mock_pdf
    
    extracted = ResumeParser.extract_text_from_pdf(b"dummy pdf bytes")
    assert "Page 1 Content" in extracted
    assert "Page 2 Content" in extracted
    mock_pdf_open.assert_called_once()

@patch("docx.Document")
def test_extract_text_from_docx(mock_docx_document):
    # Mock docx structure: document has paragraphs and tables
    mock_doc = MagicMock()
    
    # Paragraphs
    p1 = MagicMock()
    p1.text = "Paragraph 1 text"
    p2 = MagicMock()
    p2.text = "Paragraph 2 text"
    mock_doc.paragraphs = [p1, p2]
    
    # Tables
    mock_table = MagicMock()
    mock_row = MagicMock()
    mock_cell = MagicMock()
    mock_cell.text = "Table Cell Text"
    mock_row.cells = [mock_cell]
    mock_table.rows = [mock_row]
    mock_doc.tables = [mock_table]
    
    mock_docx_document.return_value = mock_doc
    
    extracted = ResumeParser.extract_text_from_docx(b"dummy docx bytes")
    assert "Paragraph 1 text" in extracted
    assert "Paragraph 2 text" in extracted
    assert "Table Cell Text" in extracted
    mock_docx_document.assert_called_once()

@patch("backend.app.services.parser.ResumeParser.get_easyocr_reader")
def test_extract_text_from_image(mock_get_reader):
    mock_reader = MagicMock()
    mock_reader.readtext.return_value = ["Line 1 text from image", "Line 2 text from image"]
    mock_get_reader.return_value = mock_reader
    
    # Generate valid PNG bytes in memory so PIL can open it without error
    from PIL import Image
    import io
    img = Image.new('RGB', (10, 10), color='white')
    img_bytes = io.BytesIO()
    img.save(img_bytes, format='PNG')
    valid_png_bytes = img_bytes.getvalue()
    
    extracted = ResumeParser.extract_text_from_image(valid_png_bytes)
    assert "Line 1 text from image" in extracted
    assert "Line 2 text from image" in extracted
    mock_get_reader.assert_called_once()

@patch("backend.app.services.parser.ResumeParser.extract_text_from_image")
def test_parse_resume_image(mock_extract_text):
    mock_extract_text.return_value = "Candidate Name\nExperience\n• Developed backend"
    
    resume_data = ResumeParser.parse_resume(b"dummy bytes", "resume.png")
    assert resume_data.metadata["file_type"] == "png"
    assert resume_data.metadata["candidate_name"] == "Candidate Name"
    assert len(resume_data.sections) > 0
    mock_extract_text.assert_called_once_with(b"dummy bytes")

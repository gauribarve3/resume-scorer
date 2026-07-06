import re
import io
from typing import List, Dict, Optional, Tuple
import pdfplumber
import docx
from backend.app.core.schemas import ResumeData, ResumeSection, JobDescription

# Common section headers map to clean normalized titles
SECTION_HEADERS_MAP = {
    "summary": ["summary", "profile", "objective", "professional summary", "about me", "professional profile"],
    "experience": ["experience", "work experience", "employment", "work history", "professional experience", "employment history", "career history"],
    "education": ["education", "academic background", "academic history", "credentials", "academic qualification", "qualifications"],
    "skills": ["skills", "technical skills", "technologies", "expertise", "competencies", "core competencies", "skills & tools", "technical expertise"],
    "projects": ["projects", "personal projects", "academic projects", "key projects", "selected projects"],
    "certifications": ["certifications", "certs", "licenses", "awards", "honors", "publications"]
}

# Regex to detect bullet symbols
BULLET_PREFIX_REGEX = re.compile(r"^[\s•\-*▪◦■○✓➔➢•]*")

def clean_bullet_text(text: str) -> str:
    """Removes leading bullet points, special characters, and trims whitespace."""
    text = BULLET_PREFIX_REGEX.sub("", text)
    return text.strip()

def split_into_sentences(text: str) -> List[str]:
    """Splits a block of text into sentences.
    Uses a simple regex fallback to avoid dependency errors, but cleans up nicely.
    """
    if not text:
        return []
    # Regex split on period, exclamation, question mark followed by space and capital letter
    sentence_endings = re.compile(r'(?<!\w\.\w.)(?<![A-Z][a-z]\.)(?<=\.|\?|\!)\s')
    sentences = sentence_endings.split(text)
    return [s.strip() for s in sentences if s.strip()]

class ResumeParser:
    @staticmethod
    def extract_text_from_pdf(file_bytes: bytes) -> str:
        """Extracts raw text from a PDF file using PyMuPDF (fitz) with pdfplumber as fallback."""
        text = ""
        try:
            import pymupdf
            doc = pymupdf.open(stream=file_bytes, filetype="pdf")
            for page in doc:
                page_text = page.get_text()
                if page_text:
                    text += page_text + "\n"
            if text.strip():
                return text
        except Exception:
            pass

        # Fallback to pdfplumber
        text = ""
        try:
            with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
                for page in pdf.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text += page_text + "\n"
        except Exception:
            pass
        return text

    @staticmethod
    def extract_text_from_docx(file_bytes: bytes) -> str:
        """Extracts raw text from a DOCX file using python-docx."""
        doc = docx.Document(io.BytesIO(file_bytes))
        paragraphs = []
        for para in doc.paragraphs:
            if para.text.strip():
                paragraphs.append(para.text)
        
        # Also parse tables to catch any content inside grid layouts
        for table in doc.tables:
            for row in table.rows:
                for cell in row.cells:
                    cell_text = cell.text.strip()
                    if cell_text:
                        # Split by newline to preserve paragraph layout inside cells
                        paragraphs.extend([p.strip() for p in cell_text.split("\n") if p.strip()])
                        
        return "\n".join(paragraphs)

    _easyocr_reader = None

    @classmethod
    def get_easyocr_reader(cls):
        """Lazily instantiates and caches the EasyOCR Reader on CPU."""
        if cls._easyocr_reader is None:
            import easyocr
            # Force CPU execution for stable, lightweight local deployment
            cls._easyocr_reader = easyocr.Reader(['en'], gpu=False)
        return cls._easyocr_reader

    @classmethod
    def extract_text_from_image(cls, file_bytes: bytes) -> str:
        """Extracts text from image bytes (PNG, JPG, JPEG) using local EasyOCR."""
        try:
            from PIL import Image
            import numpy as np
            img = Image.open(io.BytesIO(file_bytes))
            if img.mode != 'RGB':
                img = img.convert('RGB')
            img_np = np.array(img)
            reader = cls.get_easyocr_reader()
            results = reader.readtext(img_np, detail=0)
            if results:
                return "\n".join(results)
        except Exception as e:
            raise ValueError(f"OCR processing failed: {str(e)}")
        return ""

    @classmethod
    def parse_resume(cls, file_bytes: bytes, file_name: str) -> ResumeData:
        """Parses a resume from bytes (PDF, DOCX, or Image) into structured ResumeData."""
        file_ext = file_name.split(".")[-1].lower()
        if file_ext == "pdf":
            raw_text = cls.extract_text_from_pdf(file_bytes)
        elif file_ext in ["docx", "doc"]:
            raw_text = cls.extract_text_from_docx(file_bytes)
        elif file_ext in ["png", "jpg", "jpeg"]:
            raw_text = cls.extract_text_from_image(file_bytes)
        else:
            raise ValueError(f"Unsupported file format: {file_ext}")

        # Basic metadata
        metadata = {
            "file_name": file_name,
            "file_type": file_ext,
        }
        
        # Try to extract candidate name (usually first non-empty line of text)
        lines = [line.strip() for line in raw_text.split("\n")]
        non_empty_lines = [l for l in lines if l]
        if non_empty_lines:
            metadata["candidate_name"] = non_empty_lines[0]
            
        # Parse sections
        sections = cls.segment_sections(raw_text)
        
        return ResumeData(
            raw_text=raw_text,
            metadata=metadata,
            sections=sections
        )

    @staticmethod
    def identify_section_header(line: str) -> Optional[str]:
        """Checks if a line acts as a section header and returns the normalized category."""
        clean_line = line.strip().lower()
        # Header candidate must be relatively short and not empty
        if not clean_line or len(clean_line) > 40 or len(clean_line.split()) > 5:
            return None
            
        # Strip trailing colon if present
        if clean_line.endswith(":"):
            clean_line = clean_line[:-1].strip()

        for category, headers in SECTION_HEADERS_MAP.items():
            if clean_line in headers:
                return category
        return None

    @classmethod
    def segment_sections(cls, raw_text: str) -> List[ResumeSection]:
        """Segments raw resume text into sections using rule-based header matching."""
        lines = raw_text.split("\n")
        sections_dict: Dict[str, List[str]] = {}
        current_section = "header"  # Default section for text before any headers are identified
        
        for line in lines:
            stripped = line.strip()
            if not stripped:
                continue
                
            header_category = cls.identify_section_header(stripped)
            if header_category:
                current_section = header_category
                if current_section not in sections_dict:
                    sections_dict[current_section] = []
            else:
                # If it's a bullet point, clean it up and add it
                cleaned = clean_bullet_text(stripped)
                if cleaned:
                    if current_section not in sections_dict:
                        sections_dict[current_section] = []
                    sections_dict[current_section].append(cleaned)
                    
        # Convert dictionary to schema list
        # Map categories to friendly readable titles
        title_mapping = {
            "header": "Contact & Info",
            "summary": "Professional Summary",
            "experience": "Work Experience",
            "education": "Education",
            "skills": "Skills & Technologies",
            "projects": "Projects",
            "certifications": "Certifications & Awards"
        }
        
        results = []
        for key, content in sections_dict.items():
            if content:  # Only include sections that contain text
                results.append(ResumeSection(
                    title=title_mapping.get(key, key.capitalize()),
                    content=content
                ))
        return results

    @staticmethod
    def parse_job_description(raw_text: str) -> JobDescription:
        """Parses a Job Description string, extracting individual requirements (sentences)."""
        if not raw_text:
            return JobDescription(raw_text="", requirements=[])
            
        # Clean whitespace
        cleaned_text = re.sub(r'\s+', ' ', raw_text).strip()
        
        # Split into sentences to capture individual requirements
        requirements = split_into_sentences(cleaned_text)
        
        return JobDescription(
            raw_text=raw_text,
            requirements=requirements
        )

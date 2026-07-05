from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional

class ResumeSection(BaseModel):
    title: str = Field(..., description="The parsed name of the section (e.g., Work Experience, Education, Skills)")
    content: List[str] = Field(..., description="List of bullet points or sentences in this section")

class ResumeData(BaseModel):
    raw_text: str = Field(..., description="The full raw text extracted from the resume file")
    metadata: Dict[str, str] = Field(default_factory=dict, description="Basic metadata (e.g., candidate name, email, phone, file type)")
    sections: List[ResumeSection] = Field(default_factory=list, description="Structured sections of the resume")

class JobDescription(BaseModel):
    raw_text: str = Field(..., description="The raw text of the job description")
    requirements: List[str] = Field(default_factory=list, description="Extracted key requirements or sentences from the job description")

class ScoreBreakdown(BaseModel):
    tfidf_score: float = Field(..., description="Keyword overlap score (0.0 to 1.0)")
    embedding_score: float = Field(..., description="Semantic embedding similarity score (0.0 to 1.0)")
    details: Dict[str, Any] = Field(default_factory=dict, description="Additional debug/scoring details (e.g., overlapping terms, bullet matching details)")

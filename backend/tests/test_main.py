import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch, MagicMock
from backend.app.main import app
from backend.app.core.schemas import ResumeData, ScoreBreakdown

client = TestClient(app)

def test_health_check():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "healthy", "service": "ResumeXray"}

def test_static_routes():
    for route in ["/", "/features", "/engine", "/faqs", "/signin"]:
        response = client.get(route)
        assert response.status_code == 200

@patch("backend.app.main.ResumeParser.parse_resume")
def test_parse_endpoint(mock_parse_resume):
    # Mock parser output
    mock_resume = ResumeData(
        raw_text="Jane Doe Resume Content",
        metadata={"candidate_name": "Jane Doe", "file_name": "resume.pdf", "file_type": "pdf"},
        sections=[]
    )
    mock_parse_resume.return_value = mock_resume

    # Send mock pdf file
    files = {"file": ("resume.pdf", b"dummy pdf content", "application/pdf")}
    response = client.post("/parse", files=files)
    
    assert response.status_code == 200
    data = response.json()
    assert data["raw_text"] == "Jane Doe Resume Content"
    assert data["metadata"]["candidate_name"] == "Jane Doe"
    mock_parse_resume.assert_called_once()

@patch("backend.app.main.calculate_comprehensive_score")
@patch("backend.app.main.ResumeParser.parse_resume")
@patch("backend.app.main.ResumeParser.parse_job_description")
def test_score_endpoint(mock_parse_jd, mock_parse_resume, mock_calculate_score):
    # Mock parse outputs
    mock_resume = ResumeData(raw_text="Resume", metadata={}, sections=[])
    mock_jd = MagicMock()
    mock_score = ScoreBreakdown(tfidf_score=0.85, embedding_score=0.90, details={})

    mock_parse_resume.return_value = mock_resume
    mock_parse_jd.return_value = mock_jd
    mock_calculate_score.return_value = mock_score

    files = {"file": ("resume.docx", b"dummy docx content", "application/vnd.openxmlformats-officedocument.wordprocessingml.document")}
    data = {"jd_text": "Looking for Python developer"}
    
    response = client.post("/score", files=files, data=data)
    
    assert response.status_code == 200
    json_data = response.json()
    assert json_data["tfidf_score"] == 0.85
    assert json_data["embedding_score"] == 0.90
    
    mock_parse_resume.assert_called_once()
    mock_parse_jd.assert_called_once_with("Looking for Python developer")
    mock_calculate_score.assert_called_once_with(mock_resume, mock_jd)

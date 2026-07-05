import pytest
# pyrefly: ignore [missing-import]
import numpy as np
from unittest.mock import MagicMock, patch
from backend.app.core.schemas import ResumeData, ResumeSection, JobDescription, ScoreBreakdown
from backend.app.services.scorers import TFIDFScorer, EmbeddingScorer, calculate_comprehensive_score

# Helper to create a dummy ResumeData
def create_dummy_resume(raw_text: str, sections_content: list = None) -> ResumeData:
    sections = []
    if sections_content:
        for title, content in sections_content:
            sections.append(ResumeSection(title=title, content=content))
    else:
        sections = [ResumeSection(title="Work Experience", content=[raw_text])]
    return ResumeData(
        raw_text=raw_text,
        metadata={"candidate_name": "Test Candidate"},
        sections=sections
    )

# Helper to create a dummy JobDescription
def create_dummy_jd(raw_text: str, requirements: list = None) -> JobDescription:
    reqs = requirements if requirements is not None else [raw_text]
    return JobDescription(
        raw_text=raw_text,
        requirements=reqs
    )


class TestTFIDFScorer:
    def test_identical_documents(self):
        scorer = TFIDFScorer()
        resume = create_dummy_resume("Python FastAPI Developer with SQL experience")
        jd = create_dummy_jd("Python FastAPI Developer with SQL experience")
        
        result = scorer.score(resume, jd)
        # Cosine similarity of identical documents should be near 1.0
        assert result.tfidf_score > 0.99
        assert "fastapi" in result.details["matching_keywords"]
        assert "developer" in result.details["matching_keywords"]

    def test_disjoint_documents(self):
        scorer = TFIDFScorer()
        resume = create_dummy_resume("Python developer programming coding")
        # Job description has completely different keywords
        jd = create_dummy_jd("medical nurse surgery hospital care")
        
        result = scorer.score(resume, jd)
        assert result.tfidf_score == 0.0
        assert len(result.details["matching_keywords"]) == 0

    def test_empty_inputs(self):
        scorer = TFIDFScorer()
        empty_resume = create_dummy_resume("")
        jd = create_dummy_jd("Python Developer")
        
        result = scorer.score(empty_resume, jd)
        assert result.tfidf_score == 0.0
        
        empty_jd = create_dummy_jd("")
        result2 = scorer.score(create_dummy_resume("Python Developer"), empty_jd)
        assert result2.tfidf_score == 0.0


class TestEmbeddingScorer:
    @patch("backend.app.services.scorers.EmbeddingScorer.get_model")
    def test_embedding_scoring_logic(self, mock_get_model):
        # We mock the model and its encode method to return deterministic vectors
        mock_model = MagicMock()
        mock_get_model.return_value = mock_model
        
        # Assume embedding dimension is 3. We have:
        # JD requirements: 2 items
        # Resume bullets: 3 items
        # Let's mock encode to return specific vectors
        # Call 1: encoding 2 JD requirements
        # Call 2: encoding 3 Resume bullets
        # We can construct the return values based on the inputs
        def mock_encode(sentences, **kwargs):
            if len(sentences) == 2:  # JD requirements
                # JD req 1: [1.0, 0.0, 0.0]
                # JD req 2: [0.0, 1.0, 0.0]
                return np.array([[1.0, 0.0, 0.0], [0.0, 1.0, 0.0]], dtype=np.float32)
            elif len(sentences) == 3:  # Resume bullets
                # Resume bullet 1: [1.0, 0.0, 0.0] -> Perfect match for JD req 1
                # Resume bullet 2: [0.0, 0.9, 0.1] -> Strong match for JD req 2
                # Resume bullet 3: [0.0, 0.0, 1.0] -> No match
                return np.array([[1.0, 0.0, 0.0], [0.0, 0.9, 0.1], [0.0, 0.0, 1.0]], dtype=np.float32)
            return np.zeros((len(sentences), 3), dtype=np.float32)
            
        mock_model.encode.side_effect = mock_encode
        
        scorer = EmbeddingScorer()
        resume = create_dummy_resume("raw text", [
            ("Work Experience", ["Bullet One", "Bullet Two", "Bullet Three"])
        ])
        jd = create_dummy_jd("JD Text", ["Requirement One", "Requirement Two"])
        
        result = scorer.score(resume, jd)
        
        # Let's calculate expected score:
        # JD Req 1 [1, 0, 0] dot Resume Bullets:
        # - Bullet 1 [1, 0, 0] -> 1.0
        # - Bullet 2 [0, 0.9, 0.1] -> 0.0
        # - Bullet 3 [0, 0, 1] -> 0.0
        # Max similarity for JD Req 1 = 1.0
        #
        # JD Req 2 [0, 1, 0] dot Resume Bullets (after normalization):
        # Bullet 2 norm is [0, 0.9, 0.1] / sqrt(0.81 + 0.01) = [0, 0.9/sqrt(0.82), 0.1/sqrt(0.82)]
        # dot product = 0.9 / sqrt(0.82) ≈ 0.99388
        # Max similarity for JD Req 2 ≈ 0.99388
        #
        # Average score = (1.0 + 0.99388) / 2 ≈ 0.99694
        
        assert result.embedding_score > 0.99
        assert len(result.details["requirement_matches"]) == 2
        assert result.details["requirement_matches"][0]["requirement"] == "Requirement One"
        assert result.details["requirement_matches"][0]["best_matching_bullet"] == "Bullet One"
        
    def test_empty_inputs(self):
        scorer = EmbeddingScorer()
        empty_resume = create_dummy_resume("", [("Experience", [])])
        jd = create_dummy_jd("Python Developer", ["Must know Python"])
        
        result = scorer.score(empty_resume, jd)
        assert result.embedding_score == 0.0
        
        empty_jd = create_dummy_jd("JD Text", [])
        result2 = scorer.score(create_dummy_resume("Python developer"), empty_jd)
        assert result2.embedding_score == 0.0


def test_comprehensive_score():
    # Test that calculate_comprehensive_score invokes both scorers and merges detail dictionaries
    with patch("backend.app.services.scorers.TFIDFScorer.score") as mock_tfidf_score, \
         patch("backend.app.services.scorers.EmbeddingScorer.score") as mock_embed_score:
         
         mock_tfidf_score.return_value = ScoreBreakdown(tfidf_score=0.8, embedding_score=0.0, details={"tf": "details"})
         mock_embed_score.return_value = ScoreBreakdown(tfidf_score=0.0, embedding_score=0.7, details={"emb": "details"})
         
         resume = create_dummy_resume("test")
         jd = create_dummy_jd("test")
         
         result = calculate_comprehensive_score(resume, jd)
         
         assert result.tfidf_score == 0.8
         assert result.embedding_score == 0.7
         assert "tfidf_details" in result.details
         assert "embedding_details" in result.details
         assert result.details["tfidf_details"] == {"tf": "details"}
         assert result.details["embedding_details"] == {"emb": "details"}

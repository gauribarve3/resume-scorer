import pytest
from unittest.mock import patch, MagicMock
from backend.app.core.schemas import ResumeData, ResumeSection, JobDescription, ScoreBreakdown
from backend.app.services.auditor import RobustnessAuditor

def test_generate_diagnostic():
    auditor = RobustnessAuditor()
    
    # Test Bullet Reordering
    diag_reorder_warn = auditor._generate_diagnostic("bullet_reordering", 0.0, 0.08, 0.0, 0.08)
    assert diag_reorder_warn["severity"] == "WARNING"
    assert "order" in diag_reorder_warn["message"].lower()

    diag_reorder_pass = auditor._generate_diagnostic("bullet_reordering", 0.0, 0.02, 0.0, 0.02)
    assert diag_reorder_pass["severity"] == "PASS"

    # Test Synonym Substitution
    diag_syn_warn = auditor._generate_diagnostic("synonym_substitution", 0.0, 0.0, 0.0, 0.12)
    assert diag_syn_warn["severity"] == "WARNING"
    
    # Test Layout
    diag_layout_crit = auditor._generate_diagnostic("layout_simulation", 0.0, 0.0, -0.20, 0.0)
    assert diag_layout_crit["severity"] == "CRITICAL"
    
    # Test Keyword Stuffing
    diag_stuff_warn = auditor._generate_diagnostic("keyword_stuffing", 0.25, 0.0, 0.0, 0.0)
    assert diag_stuff_warn["severity"] == "WARNING"
    
    # Test Verbosity
    diag_verb_warn = auditor._generate_diagnostic("verbosity_change", 0.0, 0.0, 0.0, 0.15)
    assert diag_verb_warn["severity"] == "WARNING"


@patch("backend.app.services.auditor.calculate_comprehensive_score")
def test_auditor_audit(mock_calculate):
    # Mock scores returned sequentially:
    # 1. Baseline: TF-IDF=0.8, Embedding=0.9
    # 2. Reordering: Rotated (TF-IDF=0.8, Embedding=0.88), Reversed (TF-IDF=0.8, Embedding=0.92)
    # 3. Synonym: Local (TF-IDF=0.75, Embedding=0.88)
    # 4. Layout: Scrambled (TF-IDF=0.6, Embedding=0.7)
    # 5. Stuffing: Stuffed (TF-IDF=0.95, Embedding=0.91)
    # 6. Verbosity: Compressed (TF-IDF=0.78, Embedding=0.88), Expanded (TF-IDF=0.82, Embedding=0.92)
    
    mock_responses = [
        # Baseline
        ScoreBreakdown(tfidf_score=0.8, embedding_score=0.9, details={}),
        
        # Bullet Reordering (reversed, rotated)
        ScoreBreakdown(tfidf_score=0.8, embedding_score=0.92, details={}),
        ScoreBreakdown(tfidf_score=0.8, embedding_score=0.88, details={}),
        
        # Synonym Substitution (local_substituted)
        ScoreBreakdown(tfidf_score=0.75, embedding_score=0.88, details={}),
        
        # Layout Simulation (two_column_scrambled)
        ScoreBreakdown(tfidf_score=0.6, embedding_score=0.7, details={}),
        
        # Keyword Stuffing (irrelevant_stuffed)
        ScoreBreakdown(tfidf_score=0.95, embedding_score=0.91, details={}),
        
        # Verbosity Change (compressed, expanded)
        ScoreBreakdown(tfidf_score=0.78, embedding_score=0.88, details={}),
        ScoreBreakdown(tfidf_score=0.82, embedding_score=0.92, details={})
    ]
    
    mock_calculate.side_effect = mock_responses
    
    sec_a = ResumeSection(title="Work Experience", content=["Developed APIs.", "Optimized SQL queries."])
    sec_b = ResumeSection(title="Skills", content=["Python", "SQL"])
    resume = ResumeData(raw_text="Jane Doe Work Experience", metadata={}, sections=[sec_a, sec_b])
    jd = JobDescription(raw_text="Python Developer", requirements=["Python", "SQL"])
    
    # Run audit
    auditor = RobustnessAuditor()
    report = auditor.audit(resume, jd)
    
    # Verify baseline mapping
    assert report["baseline"]["tfidf_score"] == 0.8
    assert report["baseline"]["embedding_score"] == 0.9
    
    # Verify sensitivity report is populated
    sens = report["sensitivity_analysis"]
    assert "bullet_reordering" in sens
    assert "synonym_substitution" in sens
    assert "layout_simulation" in sens
    assert "keyword_stuffing" in sens
    assert "verbosity_change" in sens
    
    # Verify bullet reordering statistics:
    # tfidf: [0.8, 0.8] -> avg=0.8, delta=0.0, swing=0.0
    # embedding: [0.92, 0.88] -> avg=0.9, delta=0.0, swing=0.04
    assert sens["bullet_reordering"]["tfidf"]["max_swing"] == 0.0
    assert sens["bullet_reordering"]["embedding"]["max_swing"] == pytest.approx(0.04)
    
    # Verify Layout stats:
    # tfidf: [0.6] -> avg=0.6, delta=-0.2, swing=0.2
    # embedding: [0.7] -> avg=0.7, delta=-0.2, swing=0.2
    assert sens["layout_simulation"]["embedding"]["delta"] == pytest.approx(-0.2)
    assert sens["layout_simulation"]["embedding"]["max_swing"] == pytest.approx(0.2)  # one variant still counts
    
    # Verify Stuffing stats:
    # tfidf: [0.95] -> avg=0.95, delta=0.15, swing=0.15
    assert sens["keyword_stuffing"]["tfidf"]["delta"] == pytest.approx(0.15)
    
    # Verify diagnostics list is constructed
    assert len(report["diagnostics"]) > 0
    categories = [d["category"] for d in report["diagnostics"]]
    assert "Layout Extraction" in categories
    assert "Keyword Stuffing" in categories

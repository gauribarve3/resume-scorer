import pytest
from backend.app.core.schemas import ResumeData, ResumeSection
from backend.app.services.perturbations.reordering import BulletReorderingPerturbation
from backend.app.services.perturbations.synonyms import SynonymSubstitutionPerturbation
from backend.app.services.perturbations.layout import LayoutSimulationPerturbation
from backend.app.services.perturbations.stuffing import KeywordStuffingPerturbation
from backend.app.services.perturbations.verbosity import VerbosityPerturbation

def create_test_resume() -> ResumeData:
    sec_a = ResumeSection(title="Work Experience", content=["Developed FastAPI microservices.", "Optimized PostgreSQL databases."])
    sec_b = ResumeSection(title="Skills", content=["Python", "SQL"])
    return ResumeData(
        raw_text="Jane Doe\nWork Experience\n• Developed FastAPI microservices.\n• Optimized PostgreSQL databases.\nSkills\n• Python\n• SQL\n",
        metadata={"candidate_name": "Jane Doe"},
        sections=[sec_a, sec_b]
    )


def test_reordering_perturbation():
    resume = create_test_resume()
    pert = BulletReorderingPerturbation()
    variants = pert.perturb(resume)
    
    # Check that we got 2 variants (reversed and rotated)
    assert len(variants) == 2
    
    var_names = [v[0] for v in variants]
    assert "reversed" in var_names
    assert "rotated" in var_names

    # Verify reversed content
    rev_res = next(v[1] for v in variants if v[0] == "reversed")
    assert rev_res.sections[0].content == ["Optimized PostgreSQL databases.", "Developed FastAPI microservices."]

    # Verify rotated content
    rot_res = next(v[1] for v in variants if v[0] == "rotated")
    assert rot_res.sections[0].content == ["Optimized PostgreSQL databases.", "Developed FastAPI microservices."]


def test_synonym_substitution_perturbation_local():
    resume = create_test_resume()
    pert = SynonymSubstitutionPerturbation()
    
    # Force local mode by ensuring GEMINI_API_KEY is not in environment
    import os
    if "GEMINI_API_KEY" in os.environ:
        del os.environ["GEMINI_API_KEY"]
        
    variants = pert.perturb(resume)
    
    # local synonym substitution variant should be returned
    assert len(variants) == 1
    var_name, local_res = variants[0]
    assert var_name == "local_substituted"
    
    # "Developed" should match local dictionary replacement -> "built"
    assert "built" in local_res.sections[0].content[0].lower()
    # "Optimized" should match local dictionary replacement -> "improved"
    assert "improved" in local_res.sections[0].content[1].lower()


def test_layout_simulation_perturbation():
    resume = create_test_resume()
    pert = LayoutSimulationPerturbation()
    variants = pert.perturb(resume)
    
    # Should scramble columns
    assert len(variants) == 1
    var_name, perturbed = variants[0]
    assert var_name == "two_column_scrambled"
    
    # Check that the two sections were merged horizontally
    scrambled_sec = perturbed.sections[0]
    assert "Scrambled Column Layout" in scrambled_sec.title
    
    # The first line should contain elements from both Work Experience and Skills zipped:
    # "Developed FastAPI microservices." and "Python"
    assert "Developed FastAPI microservices. Python" in scrambled_sec.content[0]
    assert "Optimized PostgreSQL databases. SQL" in scrambled_sec.content[1]


def test_keyword_stuffing_perturbation():
    resume = create_test_resume()
    pert = KeywordStuffingPerturbation()
    variants = pert.perturb(resume)
    
    assert len(variants) == 1
    var_name, perturbed = variants[0]
    assert var_name == "irrelevant_stuffed"
    
    # Skills section should have stuffed keywords
    skills_sec = next(s for s in perturbed.sections if "skills" in s.title.lower())
    assert any("clinical surgery nursing" in item for item in skills_sec.content)


def test_verbosity_perturbation_local():
    sec = ResumeSection(title="Work Experience", content=["Successfully developed FastAPI microservices.", "Developed PostgreSQL databases."])
    resume = ResumeData(
        raw_text="Jane Doe\nWork Experience\n• Successfully developed FastAPI microservices.\n• Developed PostgreSQL databases.\n",
        metadata={"candidate_name": "Jane Doe"},
        sections=[sec]
    )
    pert = VerbosityPerturbation()
    
    import os
    if "GEMINI_API_KEY" in os.environ:
        del os.environ["GEMINI_API_KEY"]
        
    variants = pert.perturb(resume)
    
    # Should get compressed and expanded local variants
    var_names = [v[0] for v in variants]
    assert "compressed" in var_names
    assert "expanded" in var_names
    
    # Compressed: "Developed FastAPI microservices." has no direct fluff but check behavior
    # Expanded: "Developed" -> "Successfully spearheaded..." prefix
    expanded_res = next(v[1] for v in variants if v[0] == "expanded")
    assert "spearheaded" in expanded_res.sections[0].content[1].lower()

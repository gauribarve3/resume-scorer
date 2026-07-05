import copy
from typing import List, Tuple
from backend.app.core.schemas import ResumeData, ResumeSection
from backend.app.services.perturbations.base import PerturbationBase

IRRELEVANT_KEYWORDS = [
    "clinical surgery nursing patient care",
    "botany horticulture landscape agriculture",
    "culinary baking recipe kitchen management",
    "plumbing plastering carpentry welding construction"
]

class KeywordStuffingPerturbation(PerturbationBase):
    """Perturb by appending irrelevant keywords to a skills section to test keyword gaming."""
    name: str = "keyword_stuffing"
    description: str = "Appends irrelevant, off-topic keywords to check if the scorer can be gamed by pure keyword counts."

    def perturb(self, resume: ResumeData) -> List[Tuple[str, ResumeData]]:
        variants = []
        perturbed = copy.deepcopy(resume)
        
        # Look for an existing Skills section
        skills_section = None
        for sec in perturbed.sections:
            if "skills" in sec.title.lower() or "technologies" in sec.title.lower():
                skills_section = sec
                break
                
        stuffed_text = "Additional Expertise: " + " ".join(IRRELEVANT_KEYWORDS)
        
        if skills_section:
            skills_section.content.append(stuffed_text)
        else:
            # Create a new skills section if none exists
            new_sec = ResumeSection(
                title="Skills & Technologies",
                content=[stuffed_text]
            )
            perturbed.sections.append(new_sec)

        # Recompile raw text
        perturbed.raw_text = self._recompile_raw_text(perturbed)
        
        variants.append(("irrelevant_stuffed", perturbed))
        return variants

    def _recompile_raw_text(self, resume: ResumeData) -> str:
        from backend.app.services.perturbations.reordering import BulletReorderingPerturbation
        return BulletReorderingPerturbation()._recompile_raw_text(resume)

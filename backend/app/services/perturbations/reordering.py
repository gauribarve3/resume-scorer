import random
import copy
from typing import List, Tuple
from backend.app.core.schemas import ResumeData, ResumeSection
from backend.app.services.perturbations.base import PerturbationBase

class BulletReorderingPerturbation(PerturbationBase):
    """Perturb by changing the order of bullets in sections without changing content."""
    name: str = "bullet_reordering"
    description: str = "Reorders bullets within sections (reversing and deterministic rotation) to test positional scoring bias."

    def perturb(self, resume: ResumeData) -> List[Tuple[str, ResumeData]]:
        variants = []

        # 1. Reverse Bullets
        reversed_resume = copy.deepcopy(resume)
        has_reordered_rev = False
        for section in reversed_resume.sections:
            if len(section.content) > 1:
                section.content.reverse()
                has_reordered_rev = True
        
        # Re-compile raw text to match the new order
        if has_reordered_rev:
            reversed_resume.raw_text = self._recompile_raw_text(reversed_resume)
            variants.append(("reversed", reversed_resume))

        # 2. Rotate Bullets (Deterministic shift: move first to last, second to first, etc.)
        rotated_resume = copy.deepcopy(resume)
        has_reordered_rot = False
        for section in rotated_resume.sections:
            if len(section.content) > 1:
                # Rotate left by 1 element
                section.content = section.content[1:] + [section.content[0]]
                has_reordered_rot = True
        
        if has_reordered_rot:
            rotated_resume.raw_text = self._recompile_raw_text(rotated_resume)
            variants.append(("rotated", rotated_resume))

        return variants

    def _recompile_raw_text(self, resume: ResumeData) -> str:
        """Re-compiles raw text from sections to ensure scorers get the perturbed version."""
        lines = []
        # Add basic candidate header metadata if it was parsed
        name = resume.metadata.get("candidate_name")
        if name:
            lines.append(name)
            lines.append("Email: " + resume.metadata.get("email", "candidate@example.com"))
            lines.append("\n")
            
        for sec in resume.sections:
            lines.append(sec.title)
            for bullet in sec.content:
                lines.append(f"• {bullet}")
            lines.append("\n")
        return "\n".join(lines)

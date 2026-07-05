import copy
from typing import List, Tuple
from backend.app.core.schemas import ResumeData, ResumeSection
from backend.app.services.perturbations.base import PerturbationBase

class LayoutSimulationPerturbation(PerturbationBase):
    """Simulates multi-column PDF extraction failures where text columns are read horizontally."""
    name: str = "layout_simulation"
    description: str = "Simulates a two-column extraction failure by merging lines from different sections horizontally."

    def perturb(self, resume: ResumeData) -> List[Tuple[str, ResumeData]]:
        variants = []
        
        # We need at least 2 sections containing content to simulate columns
        valid_sections = [s for s in resume.sections if len(s.content) > 0]
        if len(valid_sections) < 2:
            return variants

        # Let's simulate a two-column layout by zipping the two largest sections
        # sorting by size to find the ones with most lines
        sorted_sections = sorted(valid_sections, key=lambda s: len(s.content), reverse=True)
        sec_a = sorted_sections[0]
        sec_b = sorted_sections[1]

        perturbed = copy.deepcopy(resume)
        
        # Create scrambled content by merging bullets on the same horizontal line
        scrambled_content = []
        len_a, len_b = len(sec_a.content), len(sec_b.content)
        max_len = max(len_a, len_b)
        
        for i in range(max_len):
            if i < len_a and i < len_b:
                # Merge horizontal lines
                merged_line = f"{sec_a.content[i]} {sec_b.content[i]}"
                scrambled_content.append(merged_line)
            elif i < len_a:
                scrambled_content.append(sec_a.content[i])
            else:
                scrambled_content.append(sec_b.content[i])

        # Replace the first section's content with the scrambled content,
        # and delete the second section from the structured representation
        new_sections = []
        for s in perturbed.sections:
            if s.title == sec_a.title:
                new_sections.append(ResumeSection(
                    title=f"Scrambled Column Layout ({sec_a.title} & {sec_b.title})",
                    content=scrambled_content
                ))
            elif s.title == sec_b.title:
                # Omit Section B as it's merged into A
                continue
            else:
                new_sections.append(s)
                
        perturbed.sections = new_sections
        perturbed.raw_text = self._recompile_raw_text(perturbed)
        
        variants.append(("two_column_scrambled", perturbed))
        return variants

    def _recompile_raw_text(self, resume: ResumeData) -> str:
        from backend.app.services.perturbations.reordering import BulletReorderingPerturbation
        return BulletReorderingPerturbation()._recompile_raw_text(resume)

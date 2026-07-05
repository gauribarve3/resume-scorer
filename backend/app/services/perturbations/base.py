from typing import List, Tuple
from backend.app.core.schemas import ResumeData

class PerturbationBase:
    """Base class for all perturbation modules in the ResumeXray audit suite."""
    name: str = "Base Perturbation"
    description: str = "Base description of the perturbation."

    def perturb(self, resume: ResumeData) -> List[Tuple[str, ResumeData]]:
        """Generates perturbed variants of the input resume.

        Returns:
            List[Tuple[str, ResumeData]]: A list of tuples containing:
                - str: The sub-type/name of this specific variant.
                - ResumeData: The perturbed resume data.
        """
        raise NotImplementedError("Subclasses must implement the perturb method.")

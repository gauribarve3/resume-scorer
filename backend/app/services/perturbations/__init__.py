from backend.app.services.perturbations.base import PerturbationBase
from backend.app.services.perturbations.reordering import BulletReorderingPerturbation
from backend.app.services.perturbations.synonyms import SynonymSubstitutionPerturbation
from backend.app.services.perturbations.layout import LayoutSimulationPerturbation
from backend.app.services.perturbations.stuffing import KeywordStuffingPerturbation
from backend.app.services.perturbations.verbosity import VerbosityPerturbation

ALL_PERTURBATIONS = [
    BulletReorderingPerturbation,
    SynonymSubstitutionPerturbation,
    LayoutSimulationPerturbation,
    KeywordStuffingPerturbation,
    VerbosityPerturbation
]

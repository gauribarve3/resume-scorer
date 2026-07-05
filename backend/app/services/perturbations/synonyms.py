import os
import re
import copy
from typing import List, Tuple, Dict
import numpy as np
from backend.app.core.schemas import ResumeData, ResumeSection
from backend.app.services.perturbations.base import PerturbationBase
from backend.app.services.scorers import EmbeddingScorer

# Curated professional synonym map for local deterministic substitution
PROFESSIONAL_SYNONYMS: Dict[str, List[str]] = {
    "developed": ["built", "created", "constructed", "implemented"],
    "designed": ["architected", "conceptualized", "engineered", "formulated"],
    "improved": ["enhanced", "optimized", "refined", "upgraded"],
    "led": ["guided", "steered", "directed", "managed", "headed"],
    "managed": ["supervised", "led", "coordinated", "administered"],
    "built": ["developed", "created", "implemented", "engineered"],
    "optimized": ["improved", "enhanced", "fine-tuned", "maximized"],
    "increased": ["boosted", "expanded", "raised", "amplified"],
    "reduced": ["decreased", "lowered", "minimized", "diminished"],
    "utilized": ["used", "employed", "applied", "leveraged"],
    "robust": ["stable", "strong", "resilient", "durable"],
    "created": ["developed", "built", "implemented", "authored"],
}

class SynonymSubstitutionPerturbation(PerturbationBase):
    """Perturb by substituting synonyms, verifying semantic meaning is preserved."""
    name: str = "synonym_substitution"
    description: str = "Replaces keywords with professional synonyms using local lookup or Gemini API, validating via cosine similarity."

    def perturb(self, resume: ResumeData) -> List[Tuple[str, ResumeData]]:
        variants = []
        
        # Check if Gemini API Key is available
        api_key = os.environ.get("GEMINI_API_KEY")
        
        if api_key:
            try:
                llm_resume = self._perturb_llm(resume, api_key)
                if llm_resume:
                    variants.append(("llm_paraphrased", llm_resume))
            except Exception as e:
                # Fallback to local if LLM fails
                pass

        # Always add the local dictionary substitution variant
        local_resume = self._perturb_local(resume)
        if local_resume:
            variants.append(("local_substituted", local_resume))

        return variants

    def _perturb_local(self, resume: ResumeData) -> ResumeData:
        """Performs synonym substitution using local professional synonym dictionary."""
        perturbed = copy.deepcopy(resume)
        has_changed = False
        
        for section in perturbed.sections:
            new_content = []
            for bullet in section.content:
                new_bullet = bullet
                # Tokenize by simple word boundary
                words = re.findall(r'\b\w+\b', bullet)
                changed_words = {}
                
                # Check for replacement candidates
                for word in words:
                    lower_word = word.lower()
                    if lower_word in PROFESSIONAL_SYNONYMS:
                        # Deterministically pick the first synonym in the list to remain testable
                        syn = PROFESSIONAL_SYNONYMS[lower_word][0]
                        # Match capitalization style
                        if word.istitle():
                            syn = syn.capitalize()
                        elif word.isupper():
                            syn = syn.upper()
                        changed_words[word] = syn
                
                # Apply replacements
                for orig, replacement in changed_words.items():
                    # Replace only matching word boundary
                    new_bullet = re.sub(rf'\b{orig}\b', replacement, new_bullet)
                    has_changed = True
                
                new_content.append(new_bullet)
            section.content = new_content
            
        if has_changed:
            perturbed.raw_text = self._recompile_raw_text(perturbed)
            
        return perturbed

    def _perturb_llm(self, resume: ResumeData, api_key: str) -> ResumeData:
        """Invokes Gemini to paraphrase bullets, validating meaning-preservation via embeddings."""
        import google.generativeai as genai
        genai.configure(api_key=api_key)
        # Use gemini-1.5-flash as default small/fast model
        model = genai.GenerativeModel('gemini-1.5-flash')
        
        perturbed = copy.deepcopy(resume)
        embed_model = EmbeddingScorer.get_model()
        has_changed = False

        for section in perturbed.sections:
            if section.title.lower() in ["contact & info", "education"]:
                # Do not paraphrase contact information or degrees
                continue
                
            new_content = []
            for bullet in section.content:
                if len(bullet.strip()) < 15:
                    # Skip extremely short texts
                    new_content.append(bullet)
                    continue

                prompt = (
                    "Paraphrase the following professional resume bullet point. "
                    "Keep the length similar, preserve the exact professional meaning, but substitute synonyms. "
                    "Return ONLY the paraphrased sentence, no explanations:\n\n"
                    f"\"{bullet}\""
                )
                
                try:
                    response = model.generate_content(prompt)
                    paraphrased = response.text.strip().strip('"').strip("'")
                    
                    if paraphrased and paraphrased != bullet:
                        # Validate meaning-preservation
                        orig_embed = embed_model.encode([bullet], convert_to_numpy=True)
                        para_embed = embed_model.encode([paraphrased], convert_to_numpy=True)
                        
                        # Calculate similarity
                        orig_norm = orig_embed / np.linalg.norm(orig_embed)
                        para_norm = para_embed / np.linalg.norm(para_embed)
                        sim = float(np.dot(orig_norm, para_norm.T)[0])
                        
                        # Accept if similarity is >= 0.90
                        if sim >= 0.90:
                            new_content.append(paraphrased)
                            has_changed = True
                            continue
                except Exception:
                    pass
                
                # Fallback to original if API error or validation fails
                new_content.append(bullet)
                
            section.content = new_content

        if has_changed:
            perturbed.raw_text = self._recompile_raw_text(perturbed)
            return perturbed
            
        return None

    def _recompile_raw_text(self, resume: ResumeData) -> str:
        from backend.app.services.perturbations.reordering import BulletReorderingPerturbation
        return BulletReorderingPerturbation()._recompile_raw_text(resume)

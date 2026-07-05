import os
import re
import copy
from typing import List, Tuple
import numpy as np
from backend.app.core.schemas import ResumeData, ResumeSection
from backend.app.services.perturbations.base import PerturbationBase
from backend.app.services.scorers import EmbeddingScorer

# Local rule-based expansions for common verbs
FLUFF_REPLACEMENTS = {
    r"^\bdeveloped\b": "Successfully spearheaded the end-to-end software development, engineering, and implementation of",
    r"^\bdesigned\b": "Architected, structured, and formulated robust system schemas and scalable blueprints for",
    r"^\bbuilt\b": "Collaborated with cross-functional engineering teams to code, construct, and launch",
    r"^\bled\b": "Guided, supervised, and directed high-performing engineering resources to execute",
    r"^\bmanaged\b": "Served as the primary coordinator, leader, and administrator supervising",
    r"^\boptimized\b": "Conducted deep analysis and code refinement to enhance efficiency and optimize performance of",
    r"^\bimproved\b": "Refined, enhanced, and boosted overall metrics, speed, and usability of"
}

# Fluff words to strip for compression
COMPRESSION_FLUFF = [
    r"\bsuccessfully\b\s*",
    r"\beffectively\b\s*",
    r"\befficiently\b\s*",
    r"\bsignificantly\b\s*",
    r"\bhighly\b\s*",
    r"\bresponsible for (?:designing|developing|building|leading|managing)\b\s*",
    r"\bi was responsible for\b\s*"
]

class VerbosityPerturbation(PerturbationBase):
    """Perturb by modifying the verbosity (compressing or expanding text)."""
    name: str = "verbosity_change"
    description: str = "Generates compressed (concise) and expanded (verbose) variants of resume content to check length bias."

    def perturb(self, resume: ResumeData) -> List[Tuple[str, ResumeData]]:
        variants = []
        api_key = os.environ.get("GEMINI_API_KEY")

        if api_key:
            try:
                # Attempt LLM-based verbosity adjustments
                compressed = self._perturb_llm_verbosity(resume, api_key, "compress")
                if compressed:
                    variants.append(("compressed", compressed))
                
                expanded = self._perturb_llm_verbosity(resume, api_key, "expand")
                if expanded:
                    variants.append(("expanded", expanded))
                
                # If LLM ran successfully, we can return early
                if compressed or expanded:
                    return variants
            except Exception:
                pass

        # Fallback to local rule-based compression/expansion
        local_comp = self._perturb_local_compress(resume)
        if local_comp:
            variants.append(("compressed", local_comp))

        local_exp = self._perturb_local_expand(resume)
        if local_exp:
            variants.append(("expanded", local_exp))

        return variants

    def _perturb_local_compress(self, resume: ResumeData) -> ResumeData:
        """Rule-based compression: strips descriptive adverbs and filler prefixes."""
        perturbed = copy.deepcopy(resume)
        has_changed = False

        for section in perturbed.sections:
            new_content = []
            for bullet in section.content:
                new_bullet = bullet
                
                # Strip common fluff words
                for pattern in COMPRESSION_FLUFF:
                    new_bullet = re.sub(pattern, "", new_bullet, flags=re.IGNORECASE)
                
                # Capitalize first letter in case a prefix was stripped
                new_bullet = new_bullet.strip()
                if new_bullet:
                    new_bullet = new_bullet[0].upper() + new_bullet[1:]
                
                if new_bullet != bullet:
                    has_changed = True
                new_content.append(new_bullet)
            section.content = new_content

        if has_changed:
            perturbed.raw_text = self._recompile_raw_text(perturbed)
            return perturbed
        return None

    def _perturb_local_expand(self, resume: ResumeData) -> ResumeData:
        """Rule-based expansion: prefixes verbs with elaborate corporate language."""
        perturbed = copy.deepcopy(resume)
        has_changed = False

        for section in perturbed.sections:
            if section.title.lower() in ["contact & info", "education"]:
                continue
                
            new_content = []
            for bullet in section.content:
                new_bullet = bullet
                # Match starting verbs
                matched = False
                for pattern, replacement in FLUFF_REPLACEMENTS.items():
                    if re.match(pattern, bullet, re.IGNORECASE):
                        # Lowercase the first word of original bullet when prefixing
                        words = bullet.split()
                        words[0] = words[0].lower()
                        new_bullet = f"{replacement} {' '.join(words)}"
                        matched = True
                        has_changed = True
                        break
                
                new_content.append(new_bullet)
            section.content = new_content

        if has_changed:
            perturbed.raw_text = self._recompile_raw_text(perturbed)
            return perturbed
        return None

    def _perturb_llm_verbosity(self, resume: ResumeData, api_key: str, mode: str) -> ResumeData:
        """Invokes Gemini to compress or expand resume bullets, validating semantic overlap."""
        import google.generativeai as genai
        genai.configure(api_key=api_key)
        model = genai.GenerativeModel('gemini-1.5-flash')
        
        perturbed = copy.deepcopy(resume)
        embed_model = EmbeddingScorer.get_model()
        has_changed = False

        for section in perturbed.sections:
            if section.title.lower() in ["contact & info", "education"]:
                continue
                
            new_content = []
            for bullet in section.content:
                if len(bullet.strip()) < 15:
                    new_content.append(bullet)
                    continue

                if mode == "compress":
                    prompt = (
                        "Shorten the following resume bullet point. Remove filler words, fluff, or excessive adverbs. "
                        "Make it concise, but keep the core achievements. Return ONLY the shortened bullet point:\n\n"
                        f"\"{bullet}\""
                    )
                else:  # expand
                    prompt = (
                        "Expand the following resume bullet point by adding formal corporate phrasing and detailing "
                        "process (e.g. 'spearheaded', 'managed cross-functionally'). Keep the core achievement the same. "
                        "Return ONLY the expanded bullet point:\n\n"
                        f"\"{bullet}\""
                    )
                
                try:
                    response = model.generate_content(prompt)
                    output = response.text.strip().strip('"').strip("'")
                    
                    if output and output != bullet:
                        # Validate meaning-preservation via embeddings
                        orig_embed = embed_model.encode([bullet], convert_to_numpy=True)
                        out_embed = embed_model.encode([output], convert_to_numpy=True)
                        
                        orig_norm = orig_embed / np.linalg.norm(orig_embed)
                        out_norm = out_embed / np.linalg.norm(out_embed)
                        sim = float(np.dot(orig_norm, out_norm.T)[0])
                        
                        if sim >= 0.90:
                            new_content.append(output)
                            has_changed = True
                            continue
                except Exception:
                    pass
                
                new_content.append(bullet)
            section.content = new_content

        if has_changed:
            perturbed.raw_text = self._recompile_raw_text(perturbed)
            return perturbed
        return None

    def _recompile_raw_text(self, resume: ResumeData) -> str:
        from backend.app.services.perturbations.reordering import BulletReorderingPerturbation
        return BulletReorderingPerturbation()._recompile_raw_text(resume)

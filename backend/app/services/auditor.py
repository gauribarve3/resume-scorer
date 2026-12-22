import numpy as np
from typing import List, Dict, Any, Tuple
from backend.app.core.schemas import ResumeData, JobDescription, ScoreBreakdown
from backend.app.services.scorers import calculate_comprehensive_score
from backend.app.services.perturbations import ALL_PERTURBATIONS

class RobustnessAuditor:
    """Orchestrates robustness auditing by generating perturbations, re-scoring,

    and conducting sensitivity analysis.
    """
    def __init__(self):
        # Instantiate all registered perturbations
        self.perturbations = [p() for p in ALL_PERTURBATIONS]

    def audit(self, resume: ResumeData, jd: JobDescription) -> Dict[str, Any]:
        """Runs the entire audit pipeline: baseline scoring, perturbations, re-scoring,

        and sensitivity analysis reporting.
        """
        # 1. Compute baseline scores
        baseline = calculate_comprehensive_score(resume, jd)
        baseline_tfidf = baseline.tfidf_score
        baseline_embed = baseline.embedding_score

        # 2. Run perturbations and re-score
        results_by_type: Dict[str, List[Dict[str, Any]]] = {}
        
        for pert in self.perturbations:
            results_by_type[pert.name] = []
            variants = pert.perturb(resume)
            
            for var_name, perturbed_resume in variants:
                var_scores = calculate_comprehensive_score(perturbed_resume, jd)
                results_by_type[pert.name].append({
                    "variant_name": var_name,
                    "tfidf_score": var_scores.tfidf_score,
                    "embedding_score": var_scores.embedding_score
                })

        # 3. Sensitivity Analysis
        sensitivity_report = {}
        diagnostics = []

        for pert in self.perturbations:
            pert_results = results_by_type[pert.name]
            
            if not pert_results:
                sensitivity_report[pert.name] = {
                    "status": "skipped",
                    "reason": "No valid variants generated."
                }
                continue
                
            tfidf_scores = [r["tfidf_score"] for r in pert_results]
            embed_scores = [r["embedding_score"] for r in pert_results]

            # Swings include the original score: most tests make one variant, which alone always swings 0
            # Calculate stats for TF-IDF
            avg_tfidf = float(np.mean(tfidf_scores))
            delta_tfidf = avg_tfidf - baseline_tfidf
            swing_tfidf = float(np.ptp([baseline_tfidf, *tfidf_scores]))

            # Calculate stats for Embedding
            avg_embed = float(np.mean(embed_scores))
            delta_embed = avg_embed - baseline_embed
            swing_embed = float(np.ptp([baseline_embed, *embed_scores]))

            sensitivity_report[pert.name] = {
                "status": "completed",
                "variants_tested": len(pert_results),
                "tfidf": {
                    "average_score": avg_tfidf,
                    "delta": delta_tfidf,
                    "max_swing": swing_tfidf,
                    "all_scores": tfidf_scores
                },
                "embedding": {
                    "average_score": avg_embed,
                    "delta": delta_embed,
                    "max_swing": swing_embed,
                    "all_scores": embed_scores
                }
            }

            # Generate plain-language diagnostics (Stage 5)
            diag = self._generate_diagnostic(pert.name, delta_tfidf, swing_tfidf, delta_embed, swing_embed)
            if diag:
                diagnostics.append(diag)

        return {
            "baseline": {
                "tfidf_score": baseline_tfidf,
                "embedding_score": baseline_embed,
                "details": baseline.details
            },
            "sensitivity_analysis": sensitivity_report,
            "diagnostics": diagnostics
        }

    def _generate_diagnostic(self, pert_name: str, d_tfidf: float, s_tfidf: float, d_embed: float, s_embed: float) -> Dict[str, str]:
        """Generates plain-language robustness feedback based on score fluctuations."""
        if pert_name == "bullet_reordering":
            if s_embed > 0.05:
                return {
                    "category": "Bullet Reordering",
                    "severity": "WARNING",
                    "message": f"The semantic embedding scorer is sensitive to bullet point order (swing of {s_embed*100:.1f}%). "
                               "A robust scorer should evaluate content symmetrically regardless of positioning."
                }
            return {
                "category": "Bullet Reordering",
                "severity": "PASS",
                "message": "The semantic embedding scorer is stable against bullet point reordering."
            }
            
        elif pert_name == "synonym_substitution":
            if s_embed > 0.10:
                return {
                    "category": "Synonym Substitution",
                    "severity": "WARNING",
                    "message": f"Synonym changes cause a significant score swing ({s_embed*100:.1f}%) in semantic matching. "
                               "This suggests the embedding model lacks vocabulary alignment or is highly sensitive to wording."
                }
            return {
                "category": "Synonym Substitution",
                "severity": "PASS",
                "message": "Semantic similarity remains stable under synonym substitution."
            }
            
        elif pert_name == "layout_simulation":
            if d_embed < -0.15:
                return {
                    "category": "Layout Extraction",
                    "severity": "CRITICAL",
                    "message": f"Multi-column horizontal line extraction failures cause a severe score drop of {abs(d_embed)*100:.1f}% in semantic similarity. "
                               "Ensure candidates use simple single-column layouts for ATS compatibility."
                }
            return {
                "category": "Layout Extraction",
                "severity": "PASS",
                "message": "The system is robust against Simulated Layout Column Extraction failures."
            }
            
        elif pert_name == "keyword_stuffing":
            if d_tfidf > 0.15:
                return {
                    "category": "Keyword Stuffing",
                    "severity": "WARNING",
                    "message": f"The TF-IDF scorer is highly vulnerable to keyword stuffing (+{d_tfidf*100:.1f}% increase). "
                               "Candidates can easily game this scorer by adding off-topic skill keywords."
                }
            return {
                "category": "Keyword Stuffing",
                "severity": "PASS",
                "message": "TF-IDF scores are stable against keyword stuffing."
            }
            
        elif pert_name == "verbosity_change":
            if s_embed > 0.10:
                return {
                    "category": "Verbosity / Padding",
                    "severity": "WARNING",
                    "message": f"The semantic scorer has a length/verbosity bias (swing of {s_embed*100:.1f}%). "
                               "It may favor verbose padding or penalize concise descriptions."
                }
            return {
                "category": "Verbosity / Padding",
                "severity": "PASS",
                "message": "The scorer is stable against verbosity fluctuations."
            }
            
        return None

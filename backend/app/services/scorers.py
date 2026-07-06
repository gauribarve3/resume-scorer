import numpy as np
from typing import List, Dict, Any, Tuple
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sentence_transformers import SentenceTransformer
from backend.app.core.schemas import ResumeData, JobDescription, ScoreBreakdown

class TFIDFScorer:
    """Computes keyword overlap score between resume text and job description

    using scikit-learn's TfidfVectorizer.
    """
    def __init__(self, stop_words: str = 'english'):
        self.vectorizer = TfidfVectorizer(stop_words=stop_words)

    def score(self, resume: ResumeData, jd: JobDescription) -> ScoreBreakdown:
        """Scores a resume against a job description.

        Fits the vectorizer on the Job Description text (treating it as the corpus vocabulary),
        then transforms both the job description and the resume to compute cosine similarity.
        This provides a weighted term overlap metric without corpus instability.
        """
        # Clean inputs
        jd_text = jd.raw_text.strip()
        resume_text = resume.raw_text.strip()

        # Handle edge cases where either text is empty
        if not jd_text or not resume_text:
            return ScoreBreakdown(
                tfidf_score=0.0,
                embedding_score=0.0,
                details={"error": "Empty resume or job description text."}
            )

        try:
            # Fit vectorizer on job description to establish vocabulary
            # We wrap jd_text in a list so it forms a single-document corpus
            self.vectorizer.fit([jd_text])
            
            # Extract features/vocabulary
            vocab = self.vectorizer.get_feature_names_out()
            if len(vocab) == 0:
                # If JD has no non-stopwords
                return ScoreBreakdown(
                    tfidf_score=0.0,
                    embedding_score=0.0,
                    details={"message": "Job description contains no useful keywords after stopword filtering."}
                )

            # Transform both documents
            jd_vector = self.vectorizer.transform([jd_text])
            resume_vector = self.vectorizer.transform([resume_text])

            # Compute cosine similarity
            sim = cosine_similarity(jd_vector, resume_vector)[0][0]
            sim_val = float(sim)

            # Find matching keywords (terms present in both)
            jd_analyzer = self.vectorizer.build_analyzer()
            jd_terms = set(jd_analyzer(jd_text))
            resume_terms = set(jd_analyzer(resume_text))
            overlapping_terms = sorted(list(jd_terms.intersection(resume_terms)))

            details = {
                "vocabulary_size": len(vocab),
                "matching_keywords_count": len(overlapping_terms),
                "matching_keywords": overlapping_terms,
                "missing_keywords": sorted(list(jd_terms.difference(resume_terms)))
            }

            return ScoreBreakdown(
                tfidf_score=sim_val,
                embedding_score=0.0,  # Updated by aggregator or separately
                details=details
            )

        except Exception as e:
            return ScoreBreakdown(
                tfidf_score=0.0,
                embedding_score=0.0,
                details={"error": f"TF-IDF scoring failed: {str(e)}"}
            )


class EmbeddingScorer:
    """Computes semantic embedding similarity between resume bullets and JD requirements

    using a local sentence-transformers model.
    """
    _model = None

    @classmethod
    def get_model(cls) -> SentenceTransformer:
        """Loads and caches the SentenceTransformer model to avoid repeated disk reads."""
        if cls._model is None:
            # Use CPU execution for local determinism and simplicity
            cls._model = SentenceTransformer('all-MiniLM-L6-v2', device='cpu')
        return cls._model

    def score(self, resume: ResumeData, jd: JobDescription) -> ScoreBreakdown:
        """Scores a resume against a job description using sentence embeddings.

        Matches each JD requirement (sentence) against all resume bullet points,
        finds the best match (max cosine similarity) for each requirement,
        and averages the match scores.
        """
        # Extract flat list of resume content bullets/sentences
        resume_bullets = []
        for sec in resume.sections:
            for item in sec.content:
                # Split any compound paragraphs/sentences inside a bullet just in case
                from backend.app.services.parser import split_into_sentences
                resume_bullets.extend(split_into_sentences(item))
        
        jd_requirements = jd.requirements

        # Handle edge cases
        if not resume_bullets or not jd_requirements:
            return ScoreBreakdown(
                tfidf_score=0.0,
                embedding_score=0.0,
                details={"error": "No resume bullets or JD requirements found to embed."}
            )

        try:
            model = self.get_model()

            # Embed both collections
            embeddings_jd = model.encode(jd_requirements, convert_to_numpy=True)
            embeddings_res = model.encode(resume_bullets, convert_to_numpy=True)

            # L2 normalize embeddings for easy cosine similarity via dot product
            # norm_jd shape: (num_jd, dim), norm_res shape: (num_res, dim)
            norm_jd = embeddings_jd / np.linalg.norm(embeddings_jd, axis=1, keepdims=True)
            norm_res = embeddings_res / np.linalg.norm(embeddings_res, axis=1, keepdims=True)

            # Compute similarity matrix (num_jd, num_res)
            sim_matrix = np.dot(norm_jd, norm_res.T)

            # For each requirement, find the index and similarity of the best matching bullet
            match_details = []
            requirement_scores = []

            for i, req in enumerate(jd_requirements):
                best_match_idx = int(np.argmax(sim_matrix[i]))
                best_similarity = float(sim_matrix[i, best_match_idx])
                
                # Clip similarity to [0, 1] range for intuitive scoring
                clipped_similarity = max(0.0, min(1.0, best_similarity))
                requirement_scores.append(clipped_similarity)

                match_details.append({
                    "requirement": req,
                    "best_matching_bullet": resume_bullets[best_match_idx],
                    "similarity": clipped_similarity
                })

            # Overall embedding score is the mean of individual requirement match scores
            mean_score = float(np.mean(requirement_scores))

            return ScoreBreakdown(
                tfidf_score=0.0,  # Filled separately
                embedding_score=mean_score,
                details={
                    "requirement_matches": match_details,
                    "total_requirements_checked": len(jd_requirements),
                    "total_resume_bullets_checked": len(resume_bullets)
                }
            )

        except Exception as e:
            return ScoreBreakdown(
                tfidf_score=0.0,
                embedding_score=0.0,
                details={"error": f"Embedding scoring failed: {str(e)}"}
            )


def calculate_comprehensive_score(resume: ResumeData, jd: JobDescription) -> ScoreBreakdown:
    """Runs both TF-IDF and Embedding scorers and returns combined results."""
    tfidf_scorer = TFIDFScorer()
    embedding_scorer = EmbeddingScorer()

    tfidf_result = tfidf_scorer.score(resume, jd)
    embedding_result = embedding_scorer.score(resume, jd)

    # Merge details
    combined_details = {
        "tfidf_details": tfidf_result.details,
        "embedding_details": embedding_result.details,
        "resume_sections": [s.model_dump() for s in resume.sections]
    }

    return ScoreBreakdown(
        tfidf_score=tfidf_result.tfidf_score,
        embedding_score=embedding_result.embedding_score,
        details=combined_details
    )

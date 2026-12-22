"""Local Deep Learning & NLP Exam Evaluation Engine with Batch Grading & Collusion Detection.

Evaluates student answers against official question paper model answer keys
using TF-IDF n-gram vector embeddings, cosine semantic similarity,
technical concept/keyword matching, and optional local Ollama rubric reasoning.
Includes multi-student batch grading, grade curve distribution analysis,
and pairwise cross-student collusion/plagiarism detection.
"""
from __future__ import annotations

import json
import math
import re
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.core.ollama_client import get_ollama_client
from app.extensions import db
from app.models.campus_apps import AutomatedExamEvaluation, ExamModelAnswer


class LocalExamEvaluator:
    """Evaluates student exam answers using local NLP, DL embeddings, and collusion analysis."""

    def __init__(self, use_ollama_enhancement: bool = True):
        self.use_ollama_enhancement = use_ollama_enhancement
        self.vectorizer = TfidfVectorizer(
            ngram_range=(1, 3),
            analyzer="word",
            lowercase=True,
            stop_words="english",
        )

    def _is_keyword_present(self, kw: str, text: str) -> bool:
        kw_clean = kw.lower().strip()
        text_clean = text.lower()
        if kw_clean in text_clean:
            return True
        # Check token stems (e.g. nameserver vs nameservers)
        tokens = kw_clean.split()
        matched = 0
        for tok in tokens:
            stem = tok.rstrip("s").rstrip("ing").rstrip("ed")
            if len(stem) >= 3 and stem in text_clean:
                matched += 1
            elif tok in text_clean:
                matched += 1
        return matched == len(tokens)

    def evaluate_answer(
        self,
        question_text: str,
        model_answer: str,
        student_answer: str,
        max_marks: float = 10.0,
        key_concepts: str = "",
        semantic_weight: float = 0.60,
        keyword_weight: float = 0.40,
    ) -> Dict[str, Any]:
        """Perform semantic similarity, keyword coverage, and scoring on a student's answer."""
        student_clean = (student_answer or "").strip()
        model_clean = (model_answer or "").strip()

        if not student_clean:
            return {
                "marks_awarded": 0.0,
                "max_marks": max_marks,
                "semantic_similarity": 0.0,
                "keyword_coverage": 0.0,
                "matched_keywords": [],
                "missing_keywords": self._parse_keywords(key_concepts),
                "feedback": "No answer provided. Student left the question blank.",
                "evaluator_engine": "local_dl_tfidf",
                "confidence_score": 1.0,
                "breakdown": {
                    "semantic_score": 0.0,
                    "keyword_score": 0.0,
                    "length_factor": 0.0,
                },
            }

        # 1. Semantic Similarity via TF-IDF Vectorization & Token Overlap
        try:
            tfidf_matrix = self.vectorizer.fit_transform([model_clean, student_clean])
            raw_cos = float(cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:2])[0][0])
            raw_cos = max(0.0, min(1.0, raw_cos))
        except Exception:
            raw_cos = 0.0

        jaccard = self._jaccard_similarity(model_clean, student_clean)
        cos_sim = round(max(raw_cos, (raw_cos * 0.4) + (jaccard * 0.6)), 4)

        # 2. Key Concepts & Keyword Coverage
        expected_keywords = self._parse_keywords(key_concepts)
        matched_kw: List[str] = []
        missing_kw: List[str] = []

        if expected_keywords:
            for kw in expected_keywords:
                if self._is_keyword_present(kw, student_clean):
                    matched_kw.append(kw)
                else:
                    missing_kw.append(kw)
            keyword_score = len(matched_kw) / len(expected_keywords)
        else:
            extracted = self._extract_key_terms(model_clean)
            for kw in extracted:
                if kw in student_clean.lower():
                    matched_kw.append(kw)
                else:
                    missing_kw.append(kw)
            keyword_score = len(matched_kw) / max(1, len(extracted))

        # 3. Completeness & Length Ratio Check
        model_len = len(model_clean.split())
        student_len = len(student_clean.split())
        length_ratio = min(1.0, student_len / max(10, int(model_len * 0.4)))

        # 4. Multi-Criteria Score Calculation
        raw_score_ratio = (
            (cos_sim * semantic_weight)
            + (keyword_score * keyword_weight)
        ) * length_ratio

        # Scale to max marks with sensible rounding
        marks = round(raw_score_ratio * max_marks, 1)
        marks = min(max_marks, max(0.0, marks))

        # 5. Constructive Qualitative Feedback
        feedback_parts: List[str] = []
        if marks >= max_marks * 0.85:
            feedback_parts.append("Excellent answer demonstrating strong subject mastery and conceptual clarity.")
        elif marks >= max_marks * 0.65:
            feedback_parts.append("Good answer covering major aspects, with minor gaps in depth or specific terminology.")
        elif marks >= max_marks * 0.40:
            feedback_parts.append("Average attempt. Covers preliminary ideas but misses essential definitions and mechanisms.")
        else:
            feedback_parts.append("Inadequate answer. Crucial technical explanations and core principles are absent.")

        if matched_kw:
            feedback_parts.append(f"Successfully identified key concepts: {', '.join(matched_kw[:5])}.")
        if missing_kw:
            feedback_parts.append(f"Expected topics omitted: {', '.join(missing_kw[:5])}.")

        feedback_text = " ".join(feedback_parts)
        engine_name = "local_dl_tfidf"

        # Optional Ollama Deep Reasoning Enhancement
        if self.use_ollama_enhancement:
            ollama = get_ollama_client()
            if ollama.ping():
                try:
                    ollama_res = self._ollama_eval_assist(
                        question_text, model_clean, student_clean, max_marks
                    )
                    if ollama_res:
                        marks = round((marks * 0.7) + (ollama_res["marks"] * 0.3), 1)
                        feedback_text = f"{feedback_text}\nAI Reviewer Note: {ollama_res['notes']}"
                        engine_name = "hybrid_dl_ollama"
                except Exception:
                    pass

        return {
            "marks_awarded": marks,
            "max_marks": max_marks,
            "semantic_similarity": round(cos_sim, 3),
            "keyword_coverage": round(keyword_score, 3),
            "matched_keywords": matched_kw,
            "missing_keywords": missing_kw,
            "feedback": feedback_text,
            "evaluator_engine": engine_name,
            "confidence_score": 0.95 if engine_name == "hybrid_dl_ollama" else 0.88,
            "breakdown": {
                "semantic_score": round(cos_sim * semantic_weight * max_marks, 2),
                "keyword_score": round(keyword_score * keyword_weight * max_marks, 2),
                "length_factor": round(length_ratio, 2),
            },
        }

    def evaluate_batch(
        self,
        question_text: str,
        model_answer: str,
        submissions: List[Dict[str, Any]],
        max_marks: float = 10.0,
        key_concepts: str = "",
        detect_collusion: bool = True,
    ) -> Dict[str, Any]:
        """Evaluate an entire batch of student answers, calculating class statistics and collusion."""
        eval_results = []
        scores = []

        for sub in submissions:
            student_id = sub.get("student_id")
            student_name = sub.get("student_name", f"Student {student_id}")
            student_text = sub.get("student_answer", "")

            eval_res = self.evaluate_answer(
                question_text=question_text,
                model_answer=model_answer,
                student_answer=student_text,
                max_marks=max_marks,
                key_concepts=key_concepts,
            )
            eval_res["student_id"] = student_id
            eval_res["student_name"] = student_name
            eval_res["answer_snippet"] = student_text[:120] + "..." if len(student_text) > 120 else student_text
            eval_results.append(eval_res)
            scores.append(eval_res["marks_awarded"])

        # Cohort statistics
        score_arr = np.array(scores) if scores else np.array([0.0])
        mean_score = round(float(np.mean(score_arr)), 2)
        median_score = round(float(np.median(score_arr)), 2)
        std_dev = round(float(np.std(score_arr)), 2)
        max_score = round(float(np.max(score_arr)), 2)
        min_score = round(float(np.min(score_arr)), 2)
        pass_count = sum(1 for s in scores if s >= max_marks * 0.40)
        pass_percentage = round((pass_count / max(1, len(scores))) * 100, 1)

        # Grade Curve Distribution
        grade_dist = {
            "A+ (90-100%)": sum(1 for s in scores if s >= max_marks * 0.90),
            "A (80-89%)": sum(1 for s in scores if max_marks * 0.80 <= s < max_marks * 0.90),
            "B (65-79%)": sum(1 for s in scores if max_marks * 0.65 <= s < max_marks * 0.80),
            "C (50-64%)": sum(1 for s in scores if max_marks * 0.50 <= s < max_marks * 0.65),
            "F (<50%)": sum(1 for s in scores if s < max_marks * 0.50),
        }

        # Plagiarism / Collusion Analysis
        collusion_flags = []
        if detect_collusion and len(submissions) >= 2:
            collusion_flags = self.detect_plagiarism_matrix(submissions)

        return {
            "total_submissions": len(submissions),
            "mean_score": mean_score,
            "median_score": median_score,
            "std_dev": std_dev,
            "max_score": max_score,
            "min_score": min_score,
            "pass_percentage": pass_percentage,
            "grade_distribution": grade_dist,
            "collusion_alerts": collusion_flags,
            "results": eval_results,
        }

    def detect_plagiarism_matrix(
        self,
        submissions: List[Dict[str, Any]],
        threshold: float = 0.75,
    ) -> List[Dict[str, Any]]:
        """Calculate pairwise cosine similarity between student answers to flag collusion."""
        alerts = []
        texts = [sub.get("student_answer", "").strip() for sub in submissions]
        valid_indices = [i for i, t in enumerate(texts) if len(t.split()) >= 8]

        if len(valid_indices) < 2:
            return []

        try:
            vec = TfidfVectorizer(ngram_range=(1, 2), stop_words="english")
            corpus = [texts[i] for i in valid_indices]
            matrix = vec.fit_transform(corpus)
            sim_matrix = cosine_similarity(matrix, matrix)

            for i in range(len(valid_indices)):
                for j in range(i + 1, len(valid_indices)):
                    sim = float(sim_matrix[i, j])
                    if sim >= threshold:
                        idx_a = valid_indices[i]
                        idx_b = valid_indices[j]
                        alerts.append({
                            "student_a_id": submissions[idx_a].get("student_id"),
                            "student_a_name": submissions[idx_a].get("student_name", f"Student {idx_a}"),
                            "student_b_id": submissions[idx_b].get("student_id"),
                            "student_b_name": submissions[idx_b].get("student_name", f"Student {idx_b}"),
                            "similarity_score": round(sim, 3),
                            "similarity_percent": f"{round(sim * 100, 1)}%",
                            "severity": "CRITICAL" if sim >= 0.90 else "SUSPICIOUS",
                        })
        except Exception as e:
            logger.debug("Plagiarism matrix calculation failed: %s", e)

        return sorted(alerts, key=lambda x: x["similarity_score"], reverse=True)

    def _parse_keywords(self, key_concepts: str) -> List[str]:
        if not key_concepts:
            return []
        items = re.split(r"[,;\n]+", key_concepts)
        return [i.strip().lower() for i in items if len(i.strip()) >= 2]

    def _extract_key_terms(self, text: str) -> List[str]:
        words = re.findall(r"\b[A-Za-z]{4,}\b", text.lower())
        stopwords = {"this", "that", "with", "from", "have", "were", "which", "their", "about", "there"}
        return [w for w in set(words) if w not in stopwords][:10]

    def _jaccard_similarity(self, s1: str, s2: str) -> float:
        set1 = set(s1.lower().split())
        set2 = set(s2.lower().split())
        if not set1 or not set2:
            return 0.0
        intersection = len(set1.intersection(set2))
        union = len(set1.union(set2))
        return intersection / union if union > 0 else 0.0

    def _ollama_eval_assist(self, question: str, model_ans: str, student_ans: str, max_marks: float) -> Optional[Dict[str, Any]]:
        ollama = get_ollama_client()
        prompt = (
            f"You are a strict, objective university exam examiner.\n"
            f"Question: {question}\n"
            f"Official Model Answer: {model_ans}\n"
            f"Student Answer: {student_ans}\n"
            f"Maximum Marks: {max_marks}\n\n"
            f"Output a valid JSON object ONLY with format:\n"
            f'{{"marks": <float_score>, "notes": "<1-2 sentence constructive critique>"}}'
        )
        res = ollama.generate(prompt=prompt, system="Evaluate student answers fairly against the model key. Output valid JSON only.")
        if res.get("status") == "success":
            text = res.get("text", "")
            match = re.search(r"\{.*\}", text, re.DOTALL)
            if match:
                data = json.loads(match.group(0))
                return {
                    "marks": min(max_marks, max(0.0, float(data.get("marks", 0)))),
                    "notes": str(data.get("notes", "")),
                }
        return None


# Global singleton
_evaluator: Optional[LocalExamEvaluator] = None


def get_exam_evaluator(use_ollama_enhancement: bool = True) -> LocalExamEvaluator:
    """Return configured LocalExamEvaluator singleton."""
    global _evaluator
    if _evaluator is None or _evaluator.use_ollama_enhancement != use_ollama_enhancement:
        _evaluator = LocalExamEvaluator(use_ollama_enhancement=use_ollama_enhancement)
    return _evaluator

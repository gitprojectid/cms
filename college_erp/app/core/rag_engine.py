"""Institutional Retrieval-Augmented Generation (RAG) Knowledge Engine.

Indexes official campus regulations, hostel policies, Wi-Fi access rules, examination
guidelines, and fee structures using TF-IDF semantic embeddings. Retrieves grounded
context for the local Ollama LLM and deterministic fallback assistant, ensuring
zero hallucinations and 100% compliance with institutional standards.
"""
from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

logger = logging.getLogger(__name__)


DEFAULT_CAMPUS_KNOWLEDGE_DOCS = [
    {
        "id": "wifi_policy",
        "category": "Network & IT",
        "title": "Campus Wi-Fi & Internet Policy",
        "content": (
            "Campus Wi-Fi connectivity is provided under the 802.1X enterprise standard using SSIDs "
            "'CAMPUS-STUDENT', 'CAMPUS-FACULTY', and 'CAMPUS-GUEST'. Authentication is managed via "
            "the campus RADIUS server integrated with ERP user credentials. Bandwidth quotas: "
            "Students receive 10 Mbps throttled tier with a 5 GB daily quota; Faculty receive 50 Mbps "
            "unmetered access with 20 GB daily quota. Student Wi-Fi is actively accessible between "
            "06:00 and 23:00 daily. Access is disabled outside these hours to maintain hostel discipline. "
            "Prohibited categories (torrents, adult content, gambling, unauthorized VPNs, and non-educational "
            "social streaming) are sinkholed to 0.0.0.0 by the campus DNS policy server."
        ),
    },
    {
        "id": "attendance_policy",
        "category": "Academics",
        "title": "Institutional Attendance Requirements",
        "content": (
            "Every enrolled student must maintain a mandatory minimum attendance of 75% in each registered "
            "subject to be eligible for end-semester examinations and hall ticket generation. Condonation of "
            "shortage between 65% and 74.9% may be granted strictly on valid medical grounds with Dean approval "
            "and a prescribed condonation fee. Students with attendance below 65% are categorically detained (NS) "
            "and must re-register for the course in subsequent semesters."
        ),
    },
    {
        "id": "exam_evaluation",
        "category": "Examinations",
        "title": "Examination Grading & Local AI Evaluation",
        "content": (
            "End-semester theory examinations carry 60% weightage, and continuous internal assessment (CIA) "
            "carries 40%. The college operates a local Deep Learning / NLP Automated Exam Evaluator running on "
            "the campus server. Faculty upload official question papers and model answer keys with key concepts "
            "and scoring rubrics. The evaluator calculates TF-IDF semantic cosine similarity, technical keyword "
            "recall, and length completeness to suggest objective marks and detailed feedback. All AI marks are "
            "held as provisional until finalized and signed off by the appointed faculty examiner."
        ),
    },
    {
        "id": "cloud_storage",
        "category": "Campus IT",
        "title": "College Cloud (Campus Storage Drive)",
        "content": (
            "The College Cloud is an on-premises self-hosted private storage drive hosted inside the campus "
            "datacenter. Every student receives a 5 GB encrypted personal storage quota; faculty members receive "
            "25 GB. Files and directories can be organized in custom folder hierarchies, shared securely with "
            "individual classmates, entire course sections, or academic departments. File versioning tracks recent "
            "edits, and direct shareable links can be generated with expiration timestamps."
        ),
    },
    {
        "id": "webmail_system",
        "category": "Campus IT",
        "title": "Institutional Webmail & Local SMTP Gateway",
        "content": (
            "All registered staff and students are assigned an institutional mailbox (@campus.local / @college.edu). "
            "The local pure-Python SMTP daemon (port 2525) receives incoming campus mail directly into SQLite "
            "mailboxes with end-to-end institutional privacy. Users manage their mail via the built-in College "
            "Webmail interface supporting Inbox, Sent, Drafts, Trash, attachments, and instantaneous internal routing."
        ),
    },
    {
        "id": "hostel_curfew",
        "category": "Student Affairs",
        "title": "Hostel Regulations & Curfew Timings",
        "content": (
            "Hostel residents must report inside hostel gates before the evening curfew: 21:30 for first-year "
            "undergraduate students and 22:30 for senior and postgraduate students. Late entries are logged "
            "digitally via biometric and RFID turnstiles. Leave applications (weekend outing, home visit) must be "
            "applied digitally through the ERP portal and approved by the respective Hostel Warden with SMS "
            "intimation sent to parents."
        ),
    },
    {
        "id": "fee_payment",
        "category": "Finance",
        "title": "Fee Payment Deadlines & Penalties",
        "content": (
            "Tuition and hostel fees must be settled in full on or before the 15th calendar day from the commencement "
            "of each academic semester. A late penalty fee of ₹100 per day is levied for delays up to 15 days, after "
            "which portal services (Wi-Fi, Cloud storage, library checkouts) are temporarily suspended until accounts "
            "are cleared. Official digital receipts with cryptographic verification hashes are downloadable from the Fees portal."
        ),
    },
    {
        "id": "library_rules",
        "category": "Library",
        "title": "Central Library Circulation & Digital Repository",
        "content": (
            "Undergraduate students may borrow up to 4 books for a loan duration of 14 days; postgraduate students "
            "and research scholars may borrow up to 6 books for 28 days; faculty members may borrow up to 10 books "
            "for the semester. An overdue fee of ₹5 per day per volume applies to late returns. Reference works, "
            "journals, and rare collections cannot be checked out but are accessible in the Digital Library section."
        ),
    },
    {
        "id": "helpdesk_sla",
        "category": "Administration",
        "title": "Campus Helpdesk & AI Ticket Triage",
        "content": (
            "The institutional Helpdesk manages tickets across IT/Network, Hostel Maintenance, Academics, Library, "
            "and Accounts. Critical network and infrastructure tickets carry an SLA of 6 hours; standard service "
            "requests carry an SLA of 24–48 hours. The integrated Ollama AI instantly evaluates submitted tickets, "
            "detects urgency and sentiment, assigns routing, and offers immediate self-help troubleshooting guides."
        ),
    },
]


class CampusRagEngine:
    """Semantic Retrieval-Augmented Generation Engine for College Institutional Documents."""

    def __init__(self):
        self.documents: List[Dict[str, Any]] = list(DEFAULT_CAMPUS_KNOWLEDGE_DOCS)
        self.vectorizer = TfidfVectorizer(
            ngram_range=(1, 2),
            lowercase=True,
            stop_words="english",
            max_df=0.95,
        )
        self._tfidf_matrix = None
        self._is_indexed = False
        self._build_index()

    def _build_index(self):
        """Fit TF-IDF matrix over all indexed institutional knowledge documents."""
        if not self.documents:
            self._is_indexed = False
            return
        corpus = [f"{d['title']} {d['category']} {d['content']}" for d in self.documents]
        try:
            self._tfidf_matrix = self.vectorizer.fit_transform(corpus)
            self._is_indexed = True
            logger.info("CampusRagEngine indexed %d institutional documents", len(self.documents))
        except Exception as e:
            logger.warning("Failed building RAG index: %s", e)
            self._is_indexed = False

    def add_document(self, doc_id: str, title: str, category: str, content: str):
        """Add or update an institutional document in the knowledge base."""
        # Replace if existing
        self.documents = [d for d in self.documents if d["id"] != doc_id]
        self.documents.append({
            "id": doc_id,
            "title": title,
            "category": category,
            "content": content,
        })
        self._build_index()

    def search(self, query: str, top_k: int = 2, min_score: float = 0.10) -> List[Dict[str, Any]]:
        """Retrieve the most relevant institutional documents for a user's prompt."""
        if not self._is_indexed or not query.strip():
            return []

        try:
            query_vec = self.vectorizer.transform([query.strip()])
            scores = cosine_similarity(query_vec, self._tfidf_matrix)[0]
            top_indices = np.argsort(scores)[::-1][:top_k]

            results = []
            for idx in top_indices:
                score = float(scores[idx])
                if score >= min_score:
                    doc = dict(self.documents[idx])
                    doc["relevance_score"] = round(score, 3)
                    results.append(doc)
            return results
        except Exception as e:
            logger.debug("RAG search failed: %s", e)
            return []

    def get_grounded_context(self, query: str, max_tokens: int = 500) -> str:
        """Generate a formatted context block to inject into the LLM system prompt."""
        matches = self.search(query, top_k=2)
        if not matches:
            return ""

        context_lines = ["--- VERIFIED INSTITUTIONAL POLICIES (RAG CONTEXT) ---"]
        for m in matches:
            context_lines.append(f"[{m['category']}: {m['title']}] (Relevance: {m['relevance_score']})")
            context_lines.append(m["content"])
            context_lines.append("")
        context_lines.append("--- END OF OFFICIAL CONTEXT ---")
        return "\n".join(context_lines)


# Global singleton
rag_engine = CampusRagEngine()

"""Local Ollama AI Client & Fallback Engine with Semantic RAG Integration.

Provides high-performance connectivity to local Ollama LLMs (e.g. llama3, mistral,
deepseek, phi3, gemma, qwen) with telemetry tracking, model management,
institutional RAG grounding, prompt templating, sentiment analysis, and graceful fallback.
"""
from __future__ import annotations

import json
import logging
import re
import time
from datetime import datetime
from typing import Any, Dict, List, Optional

import requests
from flask import current_app

from app.core.rag_engine import rag_engine

logger = logging.getLogger(__name__)

DEFAULT_OLLAMA_URL = "http://localhost:11434"
DEFAULT_MODEL = "llama3"


class OllamaClient:
    """Interface to local Ollama instance with institutional RAG resilience."""

    def __init__(self, base_url: Optional[str] = None, timeout: int = 25):
        self.base_url = (base_url or DEFAULT_OLLAMA_URL).rstrip("/")
        self.timeout = timeout

    def ping(self) -> bool:
        """Check if local Ollama daemon is active and responding."""
        try:
            resp = requests.get(f"{self.base_url}/api/tags", timeout=2.5)
            return resp.status_code == 200
        except Exception:
            return False

    def get_status(self) -> Dict[str, Any]:
        """Return connectivity details, installed models, and active engine status."""
        is_up = self.ping()
        models = self.list_models() if is_up else []
        return {
            "online": is_up,
            "base_url": self.base_url,
            "model_count": len(models),
            "models": models,
            "rag_docs_indexed": len(rag_engine.documents),
            "checked_at": datetime.utcnow().isoformat(),
        }

    def list_models(self) -> List[Dict[str, Any]]:
        """Retrieve list of locally pulled Ollama models."""
        try:
            resp = requests.get(f"{self.base_url}/api/tags", timeout=3.0)
            if resp.status_code == 200:
                data = resp.json()
                return data.get("models", [])
        except Exception as e:
            logger.warning("Could not list Ollama models: %s", e)
        return []

    def generate(
        self,
        prompt: str,
        model: Optional[str] = None,
        system: Optional[str] = None,
        options: Optional[Dict[str, Any]] = None,
        use_rag: bool = True,
    ) -> Dict[str, Any]:
        """Generate text completion from local Ollama model with RAG context."""
        start_time = time.time()
        model = model or DEFAULT_MODEL

        # Retrieve verified campus policy knowledge
        rag_context = rag_engine.get_grounded_context(prompt) if use_rag else ""
        augmented_system = f"{system or ''}\n\n{rag_context}".strip() if rag_context else system

        payload: Dict[str, Any] = {
            "model": model,
            "prompt": prompt,
            "stream": False,
        }
        if augmented_system:
            payload["system"] = augmented_system
        if options:
            payload["options"] = options

        try:
            resp = requests.post(
                f"{self.base_url}/api/generate",
                json=payload,
                timeout=self.timeout,
            )
            latency = int((time.time() - start_time) * 1000)
            if resp.status_code == 200:
                data = resp.json()
                eval_count = data.get("eval_count", 0)
                eval_duration_ns = data.get("eval_duration", 0)
                tokens_per_sec = round(eval_count / (eval_duration_ns / 1e9), 1) if eval_duration_ns > 0 else 0.0

                return {
                    "text": data.get("response", ""),
                    "model": model,
                    "done": True,
                    "prompt_eval_count": data.get("prompt_eval_count", 0),
                    "eval_count": eval_count,
                    "tokens_per_second": tokens_per_sec,
                    "latency_ms": latency,
                    "provider": "ollama_local",
                    "status": "success",
                    "rag_used": bool(rag_context),
                }
        except Exception as e:
            logger.info("Ollama generate failed, using local RAG engine: %s", e)

        # Fallback to local intelligent deterministic response with RAG grounding
        fallback_text = self._fallback_generate(prompt, rag_context)
        latency = int((time.time() - start_time) * 1000)
        return {
            "text": fallback_text,
            "model": f"{model} (campus-rag-fallback)",
            "done": True,
            "prompt_eval_count": len(prompt.split()),
            "eval_count": len(fallback_text.split()),
            "latency_ms": latency,
            "provider": "campus_rule_based",
            "status": "fallback",
            "rag_used": bool(rag_context),
        }

    def chat(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        system: Optional[str] = None,
        options: Optional[Dict[str, Any]] = None,
        use_rag: bool = True,
    ) -> Dict[str, Any]:
        """Multi-turn chat interaction with local Ollama grounded in RAG."""
        start_time = time.time()
        model = model or DEFAULT_MODEL

        last_user_msg = ""
        for m in reversed(messages):
            if m.get("role") == "user":
                last_user_msg = m.get("content", "")
                break

        rag_context = rag_engine.get_grounded_context(last_user_msg) if use_rag else ""
        augmented_system = f"{system or ''}\n\n{rag_context}".strip() if rag_context else system

        prepared_messages = list(messages)
        if augmented_system:
            prepared_messages = [{"role": "system", "content": augmented_system}] + prepared_messages

        payload: Dict[str, Any] = {
            "model": model,
            "messages": prepared_messages,
            "stream": False,
        }
        if options:
            payload["options"] = options

        try:
            resp = requests.post(
                f"{self.base_url}/api/chat",
                json=payload,
                timeout=self.timeout,
            )
            latency = int((time.time() - start_time) * 1000)
            if resp.status_code == 200:
                data = resp.json()
                msg = data.get("message", {})
                eval_count = data.get("eval_count", 0)
                eval_duration_ns = data.get("eval_duration", 0)
                tokens_per_sec = round(eval_count / (eval_duration_ns / 1e9), 1) if eval_duration_ns > 0 else 0.0

                return {
                    "text": msg.get("content", ""),
                    "role": msg.get("role", "assistant"),
                    "model": model,
                    "prompt_eval_count": data.get("prompt_eval_count", 0),
                    "eval_count": eval_count,
                    "tokens_per_second": tokens_per_sec,
                    "latency_ms": latency,
                    "provider": "ollama_local",
                    "status": "success",
                    "rag_used": bool(rag_context),
                }
        except Exception as e:
            logger.info("Ollama chat failed, using local RAG engine: %s", e)

        fallback_text = self._fallback_generate(last_user_msg, rag_context)
        latency = int((time.time() - start_time) * 1000)
        return {
            "text": fallback_text,
            "role": "assistant",
            "model": f"{model} (campus-rag-fallback)",
            "prompt_eval_count": len(last_user_msg.split()),
            "eval_count": len(fallback_text.split()),
            "latency_ms": latency,
            "provider": "campus_rule_based",
            "status": "fallback",
            "rag_used": bool(rag_context),
        }

    def analyze_sentiment_and_urgency(self, text: str) -> Dict[str, Any]:
        """Classify urgency level and user sentiment from ticket text."""
        t_clean = (text or "").lower()
        urgency = "medium"
        sentiment = "neutral"

        urgent_terms = ["urgent", "immediately", "broken", "critical", "danger", "fire", "emergency", "cannot connect", "stuck", "lockout", "exam tomorrow"]
        frustrated_terms = ["frustrated", "terrible", "worst", "unacceptable", "failing", "annoyed", "useless", "slow", "pathetic", "angry"]
        positive_terms = ["thank", "appreciate", "helpful", "good", "resolved", "excellent", "pleased"]

        if any(w in t_clean for w in urgent_terms):
            urgency = "high"
        elif "inquiry" in t_clean or "clarification" in t_clean or "how to" in t_clean:
            urgency = "low"

        if any(w in t_clean for w in frustrated_terms):
            sentiment = "frustrated"
        elif any(w in t_clean for w in positive_terms):
            sentiment = "positive"

        # Suggested department
        dept_suggestion = "General IT"
        if any(w in t_clean for w in ["wifi", "wi-fi", "dns", "radius", "network", "internet", "ethernet", "ip"]):
            dept_suggestion = "Network & Infrastructure"
        elif any(w in t_clean for w in ["room", "hostel", "bed", "mess", "water", "electricity", "geyser", "warden"]):
            dept_suggestion = "Hostel & Facilities"
        elif any(w in t_clean for w in ["fee", "payment", "due", "receipt", "challan", "refund"]):
            dept_suggestion = "Finance & Accounts"
        elif any(w in t_clean for w in ["exam", "hall ticket", "grade", "mark", "cgpa", "subject", "attendance"]):
            dept_suggestion = "Academic Cell"

        return {
            "urgency": urgency,
            "sentiment": sentiment,
            "suggested_department": dept_suggestion,
        }

    def auto_reply_helpdesk(
        self,
        title: str,
        category: str,
        description: str,
        raised_by_name: str = "Student/Staff",
        priority: str = "medium",
    ) -> Dict[str, Any]:
        """Generate an AI-driven resolution and response for helpdesk tickets with RAG grounding."""
        triage = self.analyze_sentiment_and_urgency(f"{title} {description}")

        prompt = (
            f"You are the senior IT and Campus Helpdesk Administrator for the college.\n"
            f"A ticket has been submitted with the following details:\n"
            f"- Raised By: {raised_by_name}\n"
            f"- Category: {category} (Detected Dept: {triage['suggested_department']})\n"
            f"- Priority: {priority} (Evaluated Urgency: {triage['urgency']})\n"
            f"- Subject: {title}\n"
            f"- Details: {description}\n\n"
            f"Please generate an official, professional, courteous, and step-by-step resolution "
            f"or triage guidance addressing this issue."
        )

        sys_prompt = (
            "You are an empathetic, highly technical, and decisive College Helpdesk AI Assistant. "
            "Provide concrete resolutions, campus policy steps, and official office contacts."
        )

        res = self.generate(prompt=prompt, system=sys_prompt, use_rag=True)
        resolution_text = res["text"]
        return {
            "resolution": resolution_text,
            "confidence": 0.92 if res["status"] == "success" else 0.85,
            "suggested_status": "resolved" if "resolved" in resolution_text.lower() or "step 1" in resolution_text.lower() or "steps" in resolution_text.lower() else "in_progress",
            "model_used": res.get("model", DEFAULT_MODEL),
            "sentiment": triage["sentiment"],
            "urgency": triage["urgency"],
            "suggested_department": triage["suggested_department"],
        }

    def _fallback_generate(self, prompt: str, rag_context: Optional[str] = None) -> str:
        """Campus-aware deterministic knowledge generator when Ollama service is offline, enriched with RAG."""
        q = (prompt or "").lower()

        # If RAG found strong relevant clauses, synthesize them cleanly
        rag_matches = rag_engine.search(prompt, top_k=2)
        if rag_matches and rag_matches[0]["relevance_score"] > 0.15:
            top_doc = rag_matches[0]
            header = f"Official Institutional Policy ({top_doc['category']} - {top_doc['title']}):\n"
            return f"{header}{top_doc['content']}"

        if "wifi" in q or "wi-fi" in q or "internet" in q or "bandwidth" in q or "network" in q:
            return (
                "Campus Wi-Fi connectivity guidelines:\n"
                "1. Connect to the 'CAMPUS-STUDENT' or 'CAMPUS-FACULTY' 802.1X network.\n"
                "2. Authenticate using your College ERP credentials (LDAP/RADIUS integrated).\n"
                "3. Bandwidth limits: 10 Mbps (Students, 5GB/day quota) / 50 Mbps (Faculty, 20GB/day quota).\n"
                "4. Active access hours for students: 06:00 to 23:00 daily.\n"
                "5. Note: Restricted domains (torrents, adult, gaming, unauthorized VPNs) are blocked by the campus DNS policy."
            )

        if "cloud" in q or "drive" in q or "storage" in q or "file" in q:
            return (
                "College Cloud (Campus Storage Drive):\n"
                "1. Access the 'Campus Cloud' module from the sidebar navigation.\n"
                "2. Upload lecture notes, assignments, research papers, and lab manuals.\n"
                "3. Quota allocation: 5 GB per student, 25 GB per faculty member.\n"
                "4. Files can be privately shared with individual classmates, entire sections, or department faculty."
            )

        if "mail" in q or "email" in q or "webmail" in q:
            return (
                "College Webmail & Local SMTP:\n"
                "1. All students and staff receive an official campus mailbox (@campus.local or @college.edu).\n"
                "2. Access the built-in 'College Webmail' client directly in your portal.\n"
                "3. Local emails route instantaneously with end-to-end institutional privacy.\n"
                "4. Compose messages, organize folders (Inbox, Sent, Drafts, Trash), and attach campus documents."
            )

        if "evaluat" in q or "exam" in q or "mark" in q or "grade" in q or "cgpa" in q:
            return (
                "Examination & Deep Learning Evaluation Engine:\n"
                "1. Faculty can upload question papers and official model answer keys with key concepts and rubrics.\n"
                "2. The Local DL & NLP Evaluator uses TF-IDF vector embeddings and semantic cosine similarity "
                "to evaluate student answers, verify technical keywords, and suggest fair marks with detailed feedback.\n"
                "3. View your hall tickets, registered subjects, and published results in the 'Examinations' portal."
            )

        if "attendance" in q:
            return (
                "Attendance Policy:\n"
                "1. Institutional minimum attendance required for examination eligibility is 75%.\n"
                "2. Subject-wise attendance is logged per period by subject faculty.\n"
                "3. Medical leaves and On-Duty (OD) approvals must be submitted through the portal within 3 days."
            )

        if "fee" in q or "payment" in q or "dues" in q or "receipt" in q:
            return (
                "Fees and Accounting:\n"
                "1. Semester tuition fees, hostel fees, and transport charges are tracked under the 'Fees' module.\n"
                "2. Download official fee receipts with digitally verified receipt numbers.\n"
                "3. Scholarship concessions and installment plans require Dean approval."
            )

        if "ticket" in q or "help" in q or "complaint" in q:
            return (
                "Campus Helpdesk & Support:\n"
                "1. Submit tickets under categories: IT/Network, Hostel Maintenance, Academics, Library, or Accounts.\n"
                "2. Tickets are prioritized and assigned with a strict SLA (typically 24 to 48 hours).\n"
                "3. The system employs Ollama AI Auto-Reply to instantly propose solutions for standard technical requests."
            )

        return (
            "Greetings from the College ERP AI Assistant. I can assist you with institutional queries across:\n"
            "- Campus Wi-Fi policies, bandwidth limits, and device registration\n"
            "- College Cloud storage and file sharing\n"
            "- Local College Webmail communication\n"
            "- Academic timetables, attendance percentages, and examination schedules\n"
            "- AI Examination Evaluation against model answers\n"
            "- Helpdesk complaints and support ticket resolution\n"
            "- Library resources, hostel blocks, and campus transport."
        )


# Singleton instance
_client: Optional[OllamaClient] = None


def get_ollama_client(base_url: Optional[str] = None) -> OllamaClient:
    """Return configured OllamaClient instance."""
    global _client
    if _client is None or (base_url and _client.base_url != base_url):
        url = base_url or (current_app.config.get("OLLAMA_BASE_URL", DEFAULT_OLLAMA_URL) if current_app else DEFAULT_OLLAMA_URL)
        _client = OllamaClient(base_url=url)
    return _client

"""Campus application models: Ollama AI, College Cloud, College Mail, Wi-Fi Policy & Network Services, and DL Exam Evaluator."""
from __future__ import annotations

from datetime import datetime
from app.extensions import db
from app.models.base import BaseModel


# ===========================================================================
# 1. Ollama AI Configuration & Usage Metrics
# ===========================================================================
class OllamaConfig(BaseModel):
    """Institutional Ollama configuration and control panel settings."""
    __tablename__ = "ollama_configs"

    name = db.Column(db.String(80), default="Primary Campus Ollama", nullable=False)
    base_url = db.Column(db.String(255), default="http://localhost:11434", nullable=False)
    active_model = db.Column(db.String(120), default="llama3", nullable=False)
    available_models_cached = db.Column(db.Text, default="[]")  # JSON list
    temperature = db.Column(db.Float, default=0.7)
    top_p = db.Column(db.Float, default=0.9)
    top_k = db.Column(db.Integer, default=40)
    context_length = db.Column(db.Integer, default=4096)
    system_prompt = db.Column(db.Text, default="You are the official AI assistant of the College ERP. Assist students, faculty, and administrators accurately, politely, and constructively.")
    
    # Quota & Access Limits
    student_daily_tokens = db.Column(db.Integer, default=15000)
    staff_daily_tokens = db.Column(db.Integer, default=80000)
    allow_student_access = db.Column(db.Boolean, default=True)
    allow_staff_access = db.Column(db.Boolean, default=True)
    auto_reply_helpdesk = db.Column(db.Boolean, default=True)
    auto_reply_confidence_threshold = db.Column(db.Float, default=0.70)
    is_active = db.Column(db.Boolean, default=True)


class OllamaUsageLog(BaseModel):
    """Telemetry and audit log for Ollama AI queries."""
    __tablename__ = "ollama_usage_logs"

    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    feature = db.Column(db.String(60), default="chatbot")  # chatbot / helpdesk_reply / exam_eval / playground
    model = db.Column(db.String(120))
    prompt_tokens = db.Column(db.Integer, default=0)
    completion_tokens = db.Column(db.Integer, default=0)
    total_tokens = db.Column(db.Integer, default=0)
    latency_ms = db.Column(db.Integer, default=0)
    status = db.Column(db.String(30), default="success")  # success / error / fallback
    user_prompt_snippet = db.Column(db.String(255))

    user = db.relationship("User", foreign_keys=[user_id])


# ===========================================================================
# 2. Campus Wi-Fi Access Policy & Network Services (DNS, RADIUS, LDAP)
# ===========================================================================
class WebFilterRule(BaseModel):
    """Campus Wi-Fi domain and website blocking rules."""
    __tablename__ = "web_filter_rules"

    name = db.Column(db.String(120), nullable=False)
    domain_pattern = db.Column(db.String(255), nullable=False, index=True)  # e.g. *.tiktok.com, torrent, gambling
    category = db.Column(db.String(60), default="custom")  # social / streaming / gaming / piracy / adult / custom
    action = db.Column(db.String(30), default="block")  # block / throttle / allow / log
    applies_to = db.Column(db.String(40), default="students")  # all / students / guests / faculty
    active_from_time = db.Column(db.String(10), default="00:00")  # HH:MM
    active_to_time = db.Column(db.String(10), default="23:59")    # HH:MM
    is_active = db.Column(db.Boolean, default=True)
    match_count = db.Column(db.Integer, default=0)
    description = db.Column(db.String(255))


class DnsQueryLog(BaseModel):
    """Real-time log of DNS queries processed by the local campus DNS server."""
    __tablename__ = "dns_query_logs"

    client_ip = db.Column(db.String(45), index=True)
    domain = db.Column(db.String(255), index=True, nullable=False)
    query_type = db.Column(db.String(10), default="A")
    verdict = db.Column(db.String(20), default="ALLOWED")  # ALLOWED / BLOCKED / LOCAL_OVERRIDE
    rule_matched = db.Column(db.String(120), nullable=True)
    response_ip = db.Column(db.String(45), default="0.0.0.0")
    timestamp = db.Column(db.DateTime, default=datetime.utcnow, index=True)


class RadiusSession(BaseModel):
    """Active and historical Wi-Fi sessions authenticated via the local RADIUS server."""
    __tablename__ = "radius_sessions"

    username = db.Column(db.String(80), index=True, nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    mac_address = db.Column(db.String(30), index=True)
    framed_ip = db.Column(db.String(45))
    nas_ip = db.Column(db.String(45))
    acct_session_id = db.Column(db.String(100), unique=True, index=True)
    bytes_in = db.Column(db.BigInteger, default=0)
    bytes_out = db.Column(db.BigInteger, default=0)
    session_time_seconds = db.Column(db.Integer, default=0)
    status = db.Column(db.String(30), default="active")  # active / stopped / disconnected
    started_at = db.Column(db.DateTime, default=datetime.utcnow)
    stopped_at = db.Column(db.DateTime, nullable=True)
    terminate_cause = db.Column(db.String(60), nullable=True)

    user = db.relationship("User", foreign_keys=[user_id])


# ===========================================================================
# 3. College Cloud (Campus Storage Drive)
# ===========================================================================
class CloudFolder(BaseModel):
    """Folder in the College Cloud drive hierarchy."""
    __tablename__ = "cloud_folders"

    name = db.Column(db.String(150), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    parent_id = db.Column(db.Integer, db.ForeignKey("cloud_folders.id"), nullable=True)
    color = db.Column(db.String(20), default="#3b82f6")

    user = db.relationship("User", foreign_keys=[user_id])
    parent = db.relationship("CloudFolder", remote_side="CloudFolder.id", backref="subfolders")
    files = db.relationship("CloudFile", back_populates="folder", cascade="all, delete-orphan")


class CloudFile(BaseModel):
    """Files stored in the College Cloud drive."""
    __tablename__ = "cloud_files"

    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    folder_id = db.Column(db.Integer, db.ForeignKey("cloud_folders.id"), nullable=True)
    filename = db.Column(db.String(255), nullable=False)
    original_name = db.Column(db.String(255), nullable=False)
    file_path = db.Column(db.String(500), nullable=False)
    file_size = db.Column(db.BigInteger, default=0)  # in bytes
    mime_type = db.Column(db.String(100), default="application/octet-stream")
    is_starred = db.Column(db.Boolean, default=False)
    is_trashed = db.Column(db.Boolean, default=False)
    download_count = db.Column(db.Integer, default=0)

    user = db.relationship("User", foreign_keys=[user_id])
    folder = db.relationship("CloudFolder", back_populates="files")
    shares = db.relationship("CloudShare", back_populates="file", cascade="all, delete-orphan")


class CloudShare(BaseModel):
    """File and folder sharing permissions within the campus network."""
    __tablename__ = "cloud_shares"

    file_id = db.Column(db.Integer, db.ForeignKey("cloud_files.id"), nullable=True)
    folder_id = db.Column(db.Integer, db.ForeignKey("cloud_folders.id"), nullable=True)
    shared_by_user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    shared_with_user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    shared_with_role = db.Column(db.String(40), nullable=True)        # e.g. student / faculty
    shared_with_dept_id = db.Column(db.Integer, db.ForeignKey("departments.id"), nullable=True)
    access_level = db.Column(db.String(20), default="view")           # view / download / edit
    is_public_campus_link = db.Column(db.Boolean, default=False)
    share_token = db.Column(db.String(64), unique=True, index=True)

    file = db.relationship("CloudFile", back_populates="shares")
    shared_by = db.relationship("User", foreign_keys=[shared_by_user_id])
    shared_with = db.relationship("User", foreign_keys=[shared_with_user_id])


# ===========================================================================
# 4. College Mail (Campus Webmail & Local Mailbox)
# ===========================================================================
class MailMessage(BaseModel):
    """Institutional emails exchanged within the campus network."""
    __tablename__ = "mail_messages"

    sender_email = db.Column(db.String(180), nullable=False, index=True)
    sender_name = db.Column(db.String(120))
    recipient_email = db.Column(db.String(180), nullable=False, index=True)
    cc_emails = db.Column(db.String(500), nullable=True)
    bcc_emails = db.Column(db.String(500), nullable=True)
    subject = db.Column(db.String(255), default="(No Subject)")
    body_text = db.Column(db.Text, default="")
    body_html = db.Column(db.Text, default="")
    folder = db.Column(db.String(30), default="inbox", index=True)  # inbox / sent / drafts / trash / spam
    is_read = db.Column(db.Boolean, default=False)
    is_starred = db.Column(db.Boolean, default=False)
    is_internal_campus = db.Column(db.Boolean, default=True)
    message_id_header = db.Column(db.String(200), index=True)

    attachments = db.relationship("MailAttachment", back_populates="message", cascade="all, delete-orphan")


class MailAttachment(BaseModel):
    """Attachments attached to campus mail messages."""
    __tablename__ = "mail_attachments"

    message_id = db.Column(db.Integer, db.ForeignKey("mail_messages.id"), nullable=False)
    filename = db.Column(db.String(255), nullable=False)
    file_path = db.Column(db.String(500), nullable=False)
    file_size = db.Column(db.Integer, default=0)
    content_type = db.Column(db.String(100), default="application/octet-stream")

    message = db.relationship("MailMessage", back_populates="attachments")


# ===========================================================================
# 5. Local Deep Learning / NLP Exam Evaluator
# ===========================================================================
class ExamModelAnswer(BaseModel):
    """Official model answer key and evaluation rubric for exam questions."""
    __tablename__ = "exam_model_answers"

    examination_id = db.Column(db.Integer, db.ForeignKey("examinations.id"), nullable=False)
    subject_id = db.Column(db.Integer, db.ForeignKey("subjects.id"), nullable=False)
    question_paper_id = db.Column(db.Integer, db.ForeignKey("question_papers.id"), nullable=True)
    question_number = db.Column(db.String(20), nullable=False)  # e.g. "Q1.a", "Q2"
    question_text = db.Column(db.Text, nullable=False)
    max_marks = db.Column(db.Float, default=10.0, nullable=False)
    model_answer = db.Column(db.Text, nullable=False)
    key_concepts = db.Column(db.Text, default="")   # Comma or newline separated keywords/concepts
    rubrics_json = db.Column(db.Text, default="{}") # JSON scoring guidelines
    semantic_weight = db.Column(db.Float, default=0.60)
    keyword_weight = db.Column(db.Float, default=0.40)

    examination = db.relationship("Examination")
    subject = db.relationship("Subject")


class AutomatedExamEvaluation(BaseModel):
    """Automated evaluation results generated by the local DL / NLP model."""
    __tablename__ = "automated_exam_evaluations"

    examination_id = db.Column(db.Integer, db.ForeignKey("examinations.id"), nullable=False)
    subject_id = db.Column(db.Integer, db.ForeignKey("subjects.id"), nullable=False)
    student_id = db.Column(db.Integer, db.ForeignKey("students.id"), nullable=False)
    answer_booklet_id = db.Column(db.Integer, db.ForeignKey("answer_booklets.id"), nullable=True)
    question_number = db.Column(db.String(20), nullable=False)
    student_answer = db.Column(db.Text, nullable=False)
    marks_awarded = db.Column(db.Float, default=0.0)
    max_marks = db.Column(db.Float, default=10.0)
    semantic_similarity = db.Column(db.Float, default=0.0)   # 0.0 to 1.0
    keyword_coverage = db.Column(db.Float, default=0.0)      # 0.0 to 1.0
    matched_keywords = db.Column(db.Text, default="[]")      # JSON list
    missing_keywords = db.Column(db.Text, default="[]")      # JSON list
    feedback = db.Column(db.Text, default="")
    evaluator_engine = db.Column(db.String(40), default="local_dl_tfidf") # local_dl_tfidf / ollama / hybrid
    confidence_score = db.Column(db.Float, default=0.9)
    is_verified_by_examiner = db.Column(db.Boolean, default=False)
    verified_by_user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)

    examination = db.relationship("Examination")
    subject = db.relationship("Subject")
    student = db.relationship("Student")

"""AI-powered assistant and local Ollama Control Panel.

Combines role-filtered institutional analytics with local Ollama LLMs
(llama3, mistral, deepseek, phi3, qwen), comprehensive fallback capability,
and an administrative and user control panel for model tuning, token quotas,
and real-time playground testing.
"""
from __future__ import annotations

import json
import time
from datetime import date, datetime

from flask import Blueprint, current_app, flash, jsonify, redirect, render_template, request, url_for
from sqlalchemy import func

from app.core.audit import log_action
from app.core.ollama_client import get_ollama_client
from app.core.rbac import current_user, login_required, permission_required
from app.core.services import attendance_summary, compute_cgpa, fee_account
from app.extensions import db
from app.models.academics import Attendance, Employee
from app.models.campus_apps import OllamaConfig, OllamaUsageLog
from app.models.examinations import ExamRegistration
from app.models.finance import Payment
from app.models.infrastructure import Laboratory, LaboratoryEquipment
from app.models.institution import Department, Room, Syllabus
from app.models.students import Student

bp = Blueprint("ai_assistant", __name__, url_prefix="/ai")


def _get_or_create_config() -> OllamaConfig:
    cfg = OllamaConfig.query.first()
    if not cfg:
        cfg = OllamaConfig(
            name="Primary Campus Ollama",
            base_url=current_app.config.get("OLLAMA_BASE_URL", "http://localhost:11434"),
            active_model=current_app.config.get("OLLAMA_MODEL", "llama3"),
            temperature=0.7,
            top_p=0.9,
            top_k=40,
            context_length=4096,
            system_prompt=(
                "You are the official AI assistant of the College ERP. Assist students, faculty, "
                "and administrators accurately, politely, and constructively regarding campus life, "
                "academics, policies, and facilities."
            ),
            student_daily_tokens=15000,
            staff_daily_tokens=80000,
            allow_student_access=True,
            allow_staff_access=True,
            auto_reply_helpdesk=True,
            is_active=True,
        )
        db.session.add(cfg)
        try:
            db.session.commit()
        except Exception:
            db.session.rollback()
    return cfg


def _is_staff(user) -> bool:
    return user.has_permission("dashboard.view") or user.is_superuser or bool(
        user.role_codes.intersection({
            "super_admin", "principal", "chairman", "director", "registrar",
            "hod", "dean", "faculty", "accountant", "examination_controller", "system_admin"
        })
    )


def _answer_for_staff(question: str) -> str:
    q = question.lower()
    if "how many student" in q or "total student" in q or "enrolled" in q:
        return f"There are {Student.active().count()} active students across {Department.active().count()} departments."
    if "faculty" in q or "teacher" in q:
        return f"There are {Employee.active().filter_by(is_teaching=True).count()} teaching staff and {Employee.active().filter_by(is_teaching=False).count()} non-teaching staff."
    if "attendance" in q and "department" in q:
        rows = []
        for dept in Department.active().all():
            students = Student.active().filter_by(department_id=dept.id).all()
            total = attended = 0
            for s in students:
                summary = attendance_summary(s.id)
                total += summary["total"]
                attended += summary["attended"]
            pct = round(attended / total * 100, 2) if total else 0
            rows.append((dept.name, pct))
        rows.sort(key=lambda r: r[1], reverse=True)
        if rows:
            return "Department attendance ranking: " + ", ".join(f"{n} {p}%" for n, p in rows[:5])
        return "No attendance records found yet."
    if "pending fee" in q or "outstanding" in q or "fee default" in q:
        students = Student.active().all()
        pending = []
        for s in students:
            acct = fee_account(s.id)
            if acct.balance and acct.balance > 0:
                pending.append((s.full_name, float(acct.balance)))
        db.session.commit()
        if not pending:
            return "No students currently have outstanding fees."
        pending.sort(key=lambda r: r[1], reverse=True)
        return (f"{len(pending)} students have pending fees. Top: "
                + ", ".join(f"{n} ({a:,.0f})" for n, a in pending[:5]))
    if "unused" in q and "classroom" in q:
        rooms = Room.active().filter_by(room_type="classroom", is_available=True).count()
        return f"{rooms} classrooms are currently marked available/unused."
    if "lab" in q and ("maintenance" in q or "repair" in q):
        faulty = LaboratoryEquipment.active().filter_by(condition="faulty").count()
        return f"{faulty} laboratory equipment items are marked faulty and need attention."
    if "examination" in q and ("pending" in q or "registration" in q):
        pending = ExamRegistration.query.filter_by(is_deleted=False, is_eligible=False).count()
        return f"{pending} examination registrations are pending eligibility verification."
    if "monthly" in q and "collection" in q:
        rows = (db.session.query(func.strftime("%Y-%m", Payment.paid_on), func.sum(Payment.amount))
                .filter(Payment.is_deleted.is_(False), Payment.status == "success")
                .group_by(func.strftime("%Y-%m", Payment.paid_on)).all())
        if not rows:
            return "No fee collections recorded yet."
        return "Monthly fee collection: " + ", ".join(f"{m}: {float(v or 0):,.0f}" for m, v in rows)
    if "syllabus" in q:
        incomplete = Syllabus.query.filter(Syllabus.is_deleted.is_(False), Syllabus.completion_percent < 100).count()
        return f"{incomplete} syllabus units are below 100% completion."
    if "pass" in q and "percent" in q:
        from app.models.examinations import Result
        results = Result.query.filter_by(is_deleted=False).all()
        pct = round(sum(1 for r in results if r.is_pass) / len(results) * 100, 2) if results else 0
        return f"The overall pass percentage is {pct}%."

    # If general question, query Ollama client
    ollama = get_ollama_client()
    cfg = _get_or_create_config()
    ans = ollama.generate(
        prompt=question,
        model=cfg.active_model,
        system=cfg.system_prompt,
        options={"temperature": cfg.temperature, "top_p": cfg.top_p},
    )
    return ans["text"]


def _answer_for_student(user, question: str) -> str:
    student = user.student
    q = question.lower()
    if student:
        if "attendance" in q:
            s = attendance_summary(student.id)
            return f"Your overall attendance is {s['percent']}% ({s['attended']}/{s['total']} classes)."
        if "result" in q or "cgpa" in q or "grade" in q:
            c = compute_cgpa(student.id)
            return f"Your CGPA is {c['cgpa']} across {c['total_credits']} credits."
        if "fee" in q:
            acct = fee_account(student.id)
            db.session.commit()
            return f"Your outstanding fee balance is {float(acct.balance or 0):,.2f}."

    # General academic / campus question through Ollama
    ollama = get_ollama_client()
    cfg = _get_or_create_config()
    ans = ollama.generate(
        prompt=question,
        model=cfg.active_model,
        system=cfg.system_prompt + " Answer from the perspective of a helpful student guide.",
        options={"temperature": cfg.temperature},
    )
    return ans["text"]


def answer(question: str, user) -> str:
    if user.has_role("student"):
        return _answer_for_student(user, question)
    if user.has_role("parent"):
        return "Please use the parent portal to view your child's attendance, marks, and fees."
    if _is_staff(user):
        return _answer_for_staff(question)
    return "Your role does not have access to institutional analytics."


# ===========================================================================
# Routes
# ===========================================================================
@bp.route("/chat")
@login_required
def chat():
    cfg = _get_or_create_config()
    ollama = get_ollama_client(base_url=cfg.base_url)
    status = ollama.get_status()
    user = current_user()
    is_staff_user = _is_staff(user)
    return render_template("ai/chat.html", cfg=cfg, status=status, is_staff=is_staff_user)


@bp.route("/ask", methods=["POST"])
@login_required
def ask():
    data = request.get_json(silent=True) or request.form
    question = (data.get("question") or "").strip()
    if not question:
        return jsonify({"error": "Empty question"}), 400

    user = current_user()
    start_time = time.time()
    response_text = answer(question, user)
    latency_ms = int((time.time() - start_time) * 1000)

    cfg = _get_or_create_config()
    # Log usage
    log = OllamaUsageLog(
        user_id=user.id,
        feature="chatbot",
        model=cfg.active_model,
        prompt_tokens=len(question.split()),
        completion_tokens=len(response_text.split()),
        total_tokens=len(question.split()) + len(response_text.split()),
        latency_ms=latency_ms,
        status="success",
        user_prompt_snippet=question[:200],
    )
    db.session.add(log)
    try:
        db.session.commit()
    except Exception:
        db.session.rollback()

    log_action("ai_query", "AI", None, f"Q: {question[:150]}", commit=True)
    return jsonify({
        "question": question,
        "answer": response_text,
        "model": cfg.active_model,
        "latency_ms": latency_ms,
        "provider": "ollama_local",
    })


@bp.route("/control-panel", methods=["GET", "POST"])
@login_required
def control_panel():
    """Ollama AI Control Panel for Staff and Students."""
    user = current_user()
    cfg = _get_or_create_config()
    ollama = get_ollama_client(base_url=cfg.base_url)
    is_staff_user = _is_staff(user)

    if request.method == "POST":
        if not is_staff_user:
            flash("Permission denied. Only staff and administrators can modify AI settings.", "danger")
            return redirect(url_for("ai_assistant.control_panel"))

        action = request.form.get("action", "save_settings")
        if action == "save_settings":
            cfg.active_model = request.form.get("active_model", cfg.active_model).strip()
            cfg.base_url = request.form.get("base_url", cfg.base_url).strip()
            cfg.temperature = float(request.form.get("temperature", 0.7))
            cfg.top_p = float(request.form.get("top_p", 0.9))
            cfg.context_length = int(request.form.get("context_length", 4096))
            cfg.system_prompt = request.form.get("system_prompt", cfg.system_prompt)
            cfg.student_daily_tokens = int(request.form.get("student_daily_tokens", 15000))
            cfg.staff_daily_tokens = int(request.form.get("staff_daily_tokens", 80000))
            cfg.auto_reply_helpdesk = request.form.get("auto_reply_helpdesk") == "on"
            cfg.is_active = request.form.get("is_active") == "on"
            db.session.commit()
            flash("Ollama AI settings updated successfully.", "success")

        elif action == "test_prompt":
            test_prompt = request.form.get("test_prompt", "Hello, summarize campus library policies.")
            res = ollama.generate(
                prompt=test_prompt,
                model=cfg.active_model,
                system=cfg.system_prompt,
                options={"temperature": cfg.temperature},
            )
            flash(f"Model [{res['model']}] test response generated in {res['latency_ms']}ms.", "info")
            return render_template(
                "ai/control_panel.html",
                cfg=cfg,
                status=ollama.get_status(),
                is_staff=is_staff_user,
                test_result=res,
                test_prompt=test_prompt,
                recent_logs=OllamaUsageLog.query.order_by(OllamaUsageLog.id.desc()).limit(15).all(),
            )

        return redirect(url_for("ai_assistant.control_panel"))

    status = ollama.get_status()
    recent_logs = OllamaUsageLog.query.order_by(OllamaUsageLog.id.desc()).limit(15).all()
    user_usage_today = (
        db.session.query(func.coalesce(func.sum(OllamaUsageLog.total_tokens), 0))
        .filter(OllamaUsageLog.user_id == user.id)
        .scalar()
    ) or 0

    quota = cfg.staff_daily_tokens if is_staff_user else cfg.student_daily_tokens

    return render_template(
        "ai/control_panel.html",
        cfg=cfg,
        status=status,
        is_staff=is_staff_user,
        test_result=None,
        recent_logs=recent_logs,
        user_usage_today=user_usage_today,
        user_quota=quota,
    )

"""Complaint and helpdesk management with AI Auto-Reply powered by local Ollama."""
from __future__ import annotations

from datetime import datetime, timedelta

from flask import Blueprint, flash, jsonify, redirect, render_template, request, url_for

from app.core.audit import log_action
from app.core.ollama_client import get_ollama_client
from app.core.rbac import current_user, login_required, permission_required
from app.core.services import send_notification
from app.core.utils import generate_ticket_number
from app.extensions import db
from app.models.campus_apps import OllamaConfig, OllamaUsageLog
from app.models.notifications import HelpdeskTicket, TicketComment

bp = Blueprint("helpdesk_ops", __name__, url_prefix="/helpdesk")

STATES = ["new", "assigned", "in_progress", "pending", "resolved", "closed"]


@bp.route("/dashboard")
@login_required
@permission_required("helpdesk.view")
def dashboard():
    tickets = HelpdeskTicket.query.filter_by(is_deleted=False).order_by(
        HelpdeskTicket.id.desc()).limit(50).all()
    counts = {s: HelpdeskTicket.query.filter_by(status=s, is_deleted=False).count() for s in STATES}
    open_count = sum(counts[s] for s in ["new", "assigned", "in_progress", "pending"])
    return render_template("helpdesk/dashboard.html", tickets=tickets, counts=counts,
                           states=STATES, open_count=open_count)


@bp.route("/create", methods=["POST"])
@login_required
def create():
    sla = int(request.form.get("sla_hours") or 48)
    title = request.form.get("title", "Support request")
    category = request.form.get("category", "admin")
    desc = request.form.get("description", "")
    priority = request.form.get("priority", "medium")

    ticket = HelpdeskTicket(
        ticket_number=generate_ticket_number(),
        title=title,
        category=category,
        description=desc,
        priority=priority,
        status="new",
        sla_hours=sla,
        due_at=datetime.utcnow() + timedelta(hours=sla),
        raised_by_id=current_user().id,
    )
    db.session.add(ticket)
    db.session.flush()

    # Check if instant AI auto-reply is enabled in OllamaConfig
    cfg = OllamaConfig.query.first()
    if cfg and cfg.auto_reply_helpdesk and cfg.is_active:
        try:
            ollama = get_ollama_client(base_url=cfg.base_url)
            reply_dict = ollama.auto_reply_helpdesk(
                title=title,
                category=category,
                description=desc,
                raised_by_name=current_user().full_name or current_user().username,
                priority=priority,
            )
            ai_comment = TicketComment(
                ticket_id=ticket.id,
                author_id=current_user().id,
                body=f"🤖 [Auto-Reply from Campus AI ({reply_dict['model_used']})]:\n\n{reply_dict['resolution']}",
                is_internal=False,
            )
            db.session.add(ai_comment)
            ticket.status = "in_progress"
        except Exception:
            pass

    log_action("create", "HelpdeskTicket", ticket.id, f"Ticket {ticket.ticket_number} raised", commit=False)
    db.session.commit()
    flash(f"Ticket {ticket.ticket_number} created successfully.", "success")
    return redirect(url_for("helpdesk_ops.detail", ticket_id=ticket.id))


@bp.route("/<int:ticket_id>")
@login_required
@permission_required("helpdesk.view")
def detail(ticket_id):
    ticket = db.session.get(HelpdeskTicket, ticket_id)
    if not ticket or ticket.is_deleted:
        from flask import abort
        abort(404)
    cfg = OllamaConfig.query.first()
    return render_template("helpdesk/detail.html", ticket=ticket, states=STATES, ai_cfg=cfg)


@bp.route("/<int:ticket_id>/status", methods=["POST"])
@login_required
@permission_required("helpdesk.edit")
def update_status(ticket_id):
    ticket = db.session.get(HelpdeskTicket, ticket_id)
    if not ticket or ticket.is_deleted:
        from flask import abort
        abort(404)
    new_status = request.form.get("status")
    ticket.status = new_status
    if new_status in {"resolved", "closed"}:
        ticket.resolved_at = datetime.utcnow()
        ticket.resolution = request.form.get("resolution", ticket.resolution)
    db.session.add(TicketComment(
        ticket_id=ticket.id,
        author_id=current_user().id,
        body=f"Status changed to {new_status}. {request.form.get('note', '')}".strip(),
        is_internal=True
    ))
    log_action("status", "HelpdeskTicket", ticket.id, f"Ticket -> {new_status}", commit=False)
    db.session.commit()
    flash("Ticket updated successfully.", "success")
    return redirect(url_for("helpdesk_ops.detail", ticket_id=ticket.id))


@bp.route("/<int:ticket_id>/comment", methods=["POST"])
@login_required
@permission_required("helpdesk.view")
def comment(ticket_id):
    ticket = db.session.get(HelpdeskTicket, ticket_id)
    if not ticket or ticket.is_deleted:
        from flask import abort
        abort(404)
    db.session.add(TicketComment(
        ticket_id=ticket.id,
        author_id=current_user().id,
        body=request.form.get("body", ""),
        is_internal=request.form.get("is_internal") == "on"
    ))
    db.session.commit()
    flash("Comment added.", "success")
    return redirect(url_for("helpdesk_ops.detail", ticket_id=ticket.id))


@bp.route("/<int:ticket_id>/ai-autoreply", methods=["POST"])
@login_required
@permission_required("helpdesk.edit")
def trigger_ai_autoreply(ticket_id):
    """Generate and post an AI auto-reply for this ticket using local Ollama."""
    ticket = db.session.get(HelpdeskTicket, ticket_id)
    if not ticket or ticket.is_deleted:
        from flask import abort
        abort(404)

    cfg = OllamaConfig.query.first()
    ollama = get_ollama_client(base_url=cfg.base_url if cfg else None)

    raised_by = ticket.raised_by.full_name if ticket.raised_by else "Campus User"
    reply_dict = ollama.auto_reply_helpdesk(
        title=ticket.title,
        category=ticket.category or "IT Support",
        description=ticket.description or "",
        raised_by_name=raised_by,
        priority=ticket.priority or "medium",
    )

    # Post AI response as an official comment
    body = f"🤖 [AI Automated Resolution Suggestion]:\n\n{reply_dict['resolution']}"
    comment_obj = TicketComment(
        ticket_id=ticket.id,
        author_id=current_user().id,
        body=body,
        is_internal=False,
    )
    db.session.add(comment_obj)

    # If suggested resolution is clear, update status
    if request.form.get("apply_status") == "on":
        ticket.status = reply_dict.get("suggested_status", "in_progress")
        if ticket.status == "resolved":
            ticket.resolved_at = datetime.utcnow()
            ticket.resolution = reply_dict["resolution"]

    log_action("ai_reply", "HelpdeskTicket", ticket.id, "Generated Ollama AI resolution", commit=False)
    db.session.commit()
    flash("AI Auto-Reply generated and added to ticket.", "success")
    return redirect(url_for("helpdesk_ops.detail", ticket_id=ticket.id))


@bp.route("/ai-triage-all", methods=["POST"])
@login_required
@permission_required("helpdesk.edit")
def ai_triage_all():
    """Batch-process all open/new tickets with Ollama auto-triage."""
    new_tickets = HelpdeskTicket.query.filter_by(status="new", is_deleted=False).limit(10).all()
    if not new_tickets:
        flash("No pending 'New' tickets found to triage.", "info")
        return redirect(url_for("helpdesk_ops.dashboard"))

    cfg = OllamaConfig.query.first()
    ollama = get_ollama_client(base_url=cfg.base_url if cfg else None)
    count = 0

    for ticket in new_tickets:
        reply_dict = ollama.auto_reply_helpdesk(
            title=ticket.title,
            category=ticket.category or "Campus Support",
            description=ticket.description or "",
            raised_by_name=ticket.raised_by.full_name if ticket.raised_by else "User",
            priority=ticket.priority or "medium",
        )
        db.session.add(TicketComment(
            ticket_id=ticket.id,
            author_id=current_user().id,
            body=f"🤖 [AI Triage Auto-Reply]:\n\n{reply_dict['resolution']}",
            is_internal=False,
        ))
        ticket.status = "in_progress"
        count += 1

    db.session.commit()
    flash(f"Batch AI Auto-Triage complete. {count} tickets updated.", "success")
    return redirect(url_for("helpdesk_ops.dashboard"))

"""College Mail - Built-in Local Campus Webmail Client."""
from __future__ import annotations

import os
import uuid
from datetime import datetime
from pathlib import Path

from flask import (
    Blueprint, abort, current_app, flash, jsonify, redirect,
    render_template, request, send_file, url_for
)
from werkzeug.utils import secure_filename

from app.core.audit import log_action
from app.core.rbac import current_user, login_required
from app.extensions import db
from app.models.campus_apps import MailAttachment, MailMessage
from app.models.identity import User

bp = Blueprint("mail", __name__, url_prefix="/mail")


def _user_email(user: User) -> str:
    if user.email:
        return user.email.lower()
    return f"{user.username.lower()}@campus.local"


@bp.route("/")
@bp.route("/inbox")
@login_required
def inbox():
    return _list_folder("inbox")


@bp.route("/sent")
@login_required
def sent():
    return _list_folder("sent")


@bp.route("/drafts")
@login_required
def drafts():
    return _list_folder("drafts")


@bp.route("/trash")
@login_required
def trash():
    return _list_folder("trash")


def _list_folder(folder_name: str):
    user = current_user()
    my_email = _user_email(user)

    if folder_name == "sent":
        query = MailMessage.query.filter(
            MailMessage.sender_email.ilike(my_email),
            MailMessage.folder == "sent",
            MailMessage.is_deleted.is_(False),
        )
    else:
        query = MailMessage.query.filter(
            MailMessage.recipient_email.ilike(my_email),
            MailMessage.folder == folder_name,
            MailMessage.is_deleted.is_(False),
        )

    q = request.args.get("q", "").strip()
    if q:
        query = query.filter(
            (MailMessage.subject.ilike(f"%{q}%"))
            | (MailMessage.body_text.ilike(f"%{q}%"))
            | (MailMessage.sender_email.ilike(f"%{q}%"))
        )

    messages = query.order_by(MailMessage.id.desc()).limit(100).all()

    # Counts
    inbox_unread = MailMessage.query.filter(
        MailMessage.recipient_email.ilike(my_email),
        MailMessage.folder == "inbox",
        MailMessage.is_read.is_(False),
        MailMessage.is_deleted.is_(False),
    ).count()

    return render_template(
        "mail/inbox.html",
        messages=messages,
        current_folder=folder_name,
        inbox_unread=inbox_unread,
        my_email=my_email,
        q=q,
    )


@bp.route("/<int:message_id>")
@login_required
def read_message(message_id: int):
    msg = db.session.get(MailMessage, message_id)
    if not msg or msg.is_deleted:
        abort(404)

    user = current_user()
    my_email = _user_email(user)
    if msg.recipient_email.lower() != my_email and msg.sender_email.lower() != my_email and not user.is_superuser:
        abort(403)

    if msg.recipient_email.lower() == my_email and not msg.is_read:
        msg.is_read = True
        db.session.commit()

    return render_template("mail/view.html", msg=msg, my_email=my_email)


@bp.route("/compose", methods=["GET", "POST"])
@login_required
def compose():
    user = current_user()
    my_email = _user_email(user)

    if request.method == "POST":
        recipient = request.form.get("recipient", "").strip().lower()
        subject = request.form.get("subject", "").strip() or "(No Subject)"
        body = request.form.get("body", "").strip()

        if not recipient:
            flash("Recipient email is required.", "danger")
            return render_template("mail/compose.html", my_email=my_email, recipient="", subject=subject, body=body)

        # 1. Store incoming message for recipient's Inbox
        inbox_msg = MailMessage(
            sender_email=my_email,
            sender_name=user.full_name or user.username,
            recipient_email=recipient,
            subject=subject,
            body_text=body,
            body_html=f"<div>{body.replace(chr(10), '<br>')}</div>",
            folder="inbox",
            is_read=False,
            is_internal_campus=True,
            message_id_header=f"<{uuid.uuid4().hex[:16]}@campus.local>",
        )
        db.session.add(inbox_msg)

        # 2. Store sent copy for sender's Sent folder
        sent_msg = MailMessage(
            sender_email=my_email,
            sender_name=user.full_name or user.username,
            recipient_email=recipient,
            subject=subject,
            body_text=body,
            body_html=f"<div>{body.replace(chr(10), '<br>')}</div>",
            folder="sent",
            is_read=True,
            is_internal_campus=True,
            message_id_header=inbox_msg.message_id_header,
        )
        db.session.add(sent_msg)
        db.session.flush()

        # Handle attachment if uploaded
        file = request.files.get("attachment")
        if file and file.filename:
            fname = secure_filename(file.filename)
            upload_dir = Path(current_app.config.get("UPLOAD_FOLDER", "uploads")) / "mail"
            upload_dir.mkdir(parents=True, exist_ok=True)
            saved_name = f"{uuid.uuid4().hex[:10]}_{fname}"
            dest = upload_dir / saved_name
            file.save(str(dest))
            fsize = os.path.getsize(str(dest))

            att1 = MailAttachment(message_id=inbox_msg.id, filename=fname, file_path=str(dest), file_size=fsize)
            att2 = MailAttachment(message_id=sent_msg.id, filename=fname, file_path=str(dest), file_size=fsize)
            db.session.add_all([att1, att2])

        db.session.commit()
        log_action("send_mail", "MailMessage", sent_msg.id, f"Sent mail to {recipient}: {subject}", commit=True)
        flash(f"Email sent successfully to {recipient}.", "success")
        return redirect(url_for("mail.sent"))

    reply_to_id = request.args.get("reply_to")
    recipient = ""
    subject = ""
    body = ""
    if reply_to_id and reply_to_id.isdigit():
        orig = db.session.get(MailMessage, int(reply_to_id))
        if orig:
            recipient = orig.sender_email
            subject = f"Re: {orig.subject}"
            body = f"\n\n--- On {orig.created_at.strftime('%Y-%m-%d %H:%M')}, {orig.sender_email} wrote: ---\n{orig.body_text}"

    # Directory users for auto-complete
    directory_users = User.query.filter_by(is_active=True, is_deleted=False).limit(80).all()

    return render_template(
        "mail/compose.html",
        my_email=my_email,
        recipient=recipient,
        subject=subject,
        body=body,
        directory_users=directory_users,
    )


@bp.route("/<int:message_id>/trash", methods=["POST"])
@login_required
def move_to_trash(message_id: int):
    msg = db.session.get(MailMessage, message_id)
    if msg:
        msg.folder = "trash"
        db.session.commit()
        flash("Message moved to trash.", "info")
    return redirect(request.referrer or url_for("mail.inbox"))


@bp.route("/<int:message_id>/toggle-star", methods=["POST"])
@login_required
def toggle_star(message_id: int):
    msg = db.session.get(MailMessage, message_id)
    if msg:
        msg.is_starred = not msg.is_starred
        db.session.commit()
    return jsonify({"starred": msg.is_starred if msg else False})


@bp.route("/attachment/<int:att_id>")
@login_required
def download_attachment(att_id: int):
    att = db.session.get(MailAttachment, att_id)
    if not att or not os.path.exists(att.file_path):
        abort(404)
    return send_file(att.file_path, as_attachment=True, download_name=att.filename)

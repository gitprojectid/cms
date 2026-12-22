"""Notification centre: inbox, mark-as-read and announcements."""
from datetime import datetime

from flask import Blueprint, flash, redirect, render_template, request, url_for

from app.core.audit import log_action
from app.core.rbac import current_user, login_required, permission_required
from app.extensions import db
from app.models.identity import Role
from app.models.notifications import Announcement, Notification

bp = Blueprint("notifications_ops", __name__, url_prefix="/notifications")


@bp.route("/")
@login_required
def inbox():
    notes = Notification.query.filter_by(recipient_user_id=current_user().id, is_deleted=False).order_by(
        Notification.id.desc()).limit(100).all()
    announcements = Announcement.query.filter_by(is_deleted=False, is_published=True).order_by(
        Announcement.id.desc()).limit(20).all()
    return render_template("notifications/inbox.html", notes=notes, announcements=announcements)


@bp.route("/<int:note_id>/read", methods=["POST"])
@login_required
def mark_read(note_id):
    note = db.session.get(Notification, note_id)
    if note and note.recipient_user_id == current_user().id:
        note.is_read = True
        note.read_at = datetime.utcnow()
        note.delivery_status = "read"
        db.session.commit()
    return redirect(url_for("notifications_ops.inbox"))


@bp.route("/announce", methods=["POST"])
@login_required
@permission_required("notifications.create")
def announce():
    announcement = Announcement(
        title=request.form.get("title", "Announcement"),
        body=request.form.get("body"),
        audience=request.form.get("audience", "all"),
        published_by_id=current_user().id,
        published_at=datetime.utcnow(),
        is_published=True,
    )
    db.session.add(announcement)

    # fan-out in-app notifications to the target audience
    target_users = []
    if announcement.audience == "all":
        from app.models.identity import User
        target_users = User.active().all()
    else:
        role = Role.query.filter_by(code=announcement.audience.rstrip("s")).first()
        if role:
            target_users = role.users
    for user in target_users:
        db.session.add(Notification(recipient_user_id=user.id, channel="in_app",
                                    category="general", title=announcement.title,
                                    message=announcement.body, delivery_status="sent",
                                    sent_at=datetime.utcnow()))
    log_action("announce", "Announcement", None, "Announcement published", commit=False)
    db.session.commit()
    flash("Announcement published.", "success")
    return redirect(url_for("notifications_ops.inbox"))

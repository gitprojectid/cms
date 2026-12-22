"""Notification, communication and helpdesk models."""
from app.extensions import db
from app.models.base import BaseModel


class NotificationTemplate(BaseModel):
    __tablename__ = "notification_templates"

    code = db.Column(db.String(60), unique=True)
    name = db.Column(db.String(150))
    channel = db.Column(db.String(20), default="in_app")  # email/sms/push/in_app/whatsapp
    subject = db.Column(db.String(200))
    body = db.Column(db.Text)
    variables = db.Column(db.String(255))


class Notification(BaseModel):
    __tablename__ = "notifications"

    recipient_user_id = db.Column(db.Integer, db.ForeignKey("users.id"), index=True)
    channel = db.Column(db.String(20), default="in_app")
    category = db.Column(db.String(40))  # academic/exam/fee/attendance/general/emergency
    title = db.Column(db.String(200), nullable=False)
    message = db.Column(db.Text)
    is_read = db.Column(db.Boolean, default=False)
    read_at = db.Column(db.DateTime)
    delivery_status = db.Column(db.String(20), default="queued")  # queued/sent/failed/read
    sent_at = db.Column(db.DateTime)
    reference_type = db.Column(db.String(60))
    reference_id = db.Column(db.Integer)

    recipient = db.relationship("User", foreign_keys=[recipient_user_id])


class Announcement(BaseModel):
    __tablename__ = "announcements"

    title = db.Column(db.String(200), nullable=False)
    body = db.Column(db.Text)
    audience = db.Column(db.String(40), default="all")  # all/students/faculty/parents/department
    department_id = db.Column(db.Integer, db.ForeignKey("departments.id"))
    published_by_id = db.Column(db.Integer, db.ForeignKey("users.id"))
    published_at = db.Column(db.DateTime)
    expires_at = db.Column(db.DateTime)
    is_published = db.Column(db.Boolean, default=True)


class CommunicationLog(BaseModel):
    __tablename__ = "communication_logs"

    channel = db.Column(db.String(20))
    recipient = db.Column(db.String(180))
    subject = db.Column(db.String(200))
    body = db.Column(db.Text)
    status = db.Column(db.String(20), default="sent")
    provider = db.Column(db.String(40))
    error_message = db.Column(db.String(255))
    sent_at = db.Column(db.DateTime)


class HelpdeskTicket(BaseModel):
    __tablename__ = "helpdesk_tickets"

    ticket_number = db.Column(db.String(30), unique=True, index=True)
    title = db.Column(db.String(200), nullable=False)
    category = db.Column(db.String(40))  # academic/exam/fee/hostel/transport/lab/wifi/network/computer/infrastructure/library/admin
    description = db.Column(db.Text)
    raised_by_id = db.Column(db.Integer, db.ForeignKey("users.id"))
    department_id = db.Column(db.Integer, db.ForeignKey("departments.id"))
    assigned_to_id = db.Column(db.Integer, db.ForeignKey("users.id"))
    priority = db.Column(db.String(20), default="medium")
    status = db.Column(db.String(20), default="new")  # new/assigned/in_progress/pending/resolved/closed/reopened
    sla_hours = db.Column(db.Integer, default=48)
    due_at = db.Column(db.DateTime)
    resolved_at = db.Column(db.DateTime)
    resolution = db.Column(db.Text)
    feedback_rating = db.Column(db.Integer)
    feedback_comments = db.Column(db.Text)

    comments = db.relationship("TicketComment", back_populates="ticket", cascade="all, delete-orphan")


class TicketComment(BaseModel):
    __tablename__ = "ticket_comments"

    ticket_id = db.Column(db.Integer, db.ForeignKey("helpdesk_tickets.id"), nullable=False)
    author_id = db.Column(db.Integer, db.ForeignKey("users.id"))
    body = db.Column(db.Text)
    attachment_path = db.Column(db.String(255))
    is_internal = db.Column(db.Boolean, default=False)

    ticket = db.relationship("HelpdeskTicket", back_populates="comments")

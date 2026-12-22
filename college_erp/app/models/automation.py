"""Automation engine persistence models."""
from app.extensions import db
from app.models.base import BaseModel


class WorkflowRule(BaseModel):
    __tablename__ = "workflow_rules"

    name = db.Column(db.String(150), nullable=False)
    event_key = db.Column(db.String(80), nullable=False, index=True)
    description = db.Column(db.String(255))
    action = db.Column(db.String(80))  # handler key registered in the automation engine
    conditions_json = db.Column(db.Text)
    is_enabled = db.Column(db.Boolean, default=True)
    requires_approval = db.Column(db.Boolean, default=False)
    retry_count = db.Column(db.Integer, default=0)


class WorkflowEventLog(BaseModel):
    __tablename__ = "workflow_event_logs"

    event_key = db.Column(db.String(80), index=True)
    rule_id = db.Column(db.Integer, db.ForeignKey("workflow_rules.id"))
    payload_json = db.Column(db.Text)
    status = db.Column(db.String(20), default="success")  # success/failed/skipped
    message = db.Column(db.Text)
    attempts = db.Column(db.Integer, default=1)

    rule = db.relationship("WorkflowRule")

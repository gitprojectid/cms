"""Configurable workflow automation engine.

Modules emit named events; the engine resolves the enabled :class:`WorkflowRule`
rows for that event, executes the registered handler and writes an audit entry
to ``WorkflowEventLog`` with retry tracking. Handlers use lazy imports to avoid
circular dependencies.
"""
from __future__ import annotations

import json
from datetime import datetime

from app.extensions import db
from app.models.automation import WorkflowEventLog, WorkflowRule

_HANDLERS: dict[str, callable] = {}


def handler(action: str):
    def decorator(fn):
        _HANDLERS[action] = fn
        return fn

    return decorator


def emit(event_key: str, payload: dict, commit: bool = True):
    rules = WorkflowRule.query.filter_by(event_key=event_key, is_enabled=True, is_deleted=False).all()
    results = []
    for rule in rules:
        fn = _HANDLERS.get(rule.action)
        if not fn:
            results.append(_log(rule, payload, "skipped", f"No handler registered for '{rule.action}'"))
            continue
        attempts = 0
        while attempts <= (rule.retry_count or 0):
            attempts += 1
            try:
                fn(payload)
                results.append(_log(rule, payload, "success", "ok", attempts))
                break
            except Exception as exc:  # noqa: BLE001 - surfaced in the event log
                if attempts > (rule.retry_count or 0):
                    results.append(_log(rule, payload, "failed", str(exc), attempts))
    if commit:
        db.session.commit()
    return results


def _log(rule: WorkflowRule, payload: dict, status: str, message: str, attempts: int = 1) -> WorkflowEventLog:
    entry = WorkflowEventLog(
        event_key=rule.event_key,
        rule_id=rule.id,
        payload_json=json.dumps(payload, default=str),
        status=status,
        message=message,
        attempts=attempts,
    )
    db.session.add(entry)
    return entry


# ---------------------------------------------------------------------------
# Built-in handlers
# ---------------------------------------------------------------------------
@handler("create_student_profile")
def _create_student_profile(payload: dict):
    from app.core.services import provision_email, send_notification
    from app.models.students import StudentAdmission
    from app.models.identity import User
    from app.models.students import Student

    admission = db.session.get(StudentAdmission, payload.get("admission_id"))
    if not admission or admission.student_id:
        return
    # student profile is created by the admission service; here we ensure the
    # ERP login and email account exist and notify the student.
    student = db.session.get(Student, payload.get("student_id")) if payload.get("student_id") else admission.student
    if student and student.user:
        provision_email(student.user, "student")
        send_notification(student.user.id, "Welcome to the campus ERP",
                          "Your ERP and institutional email accounts are ready.",
                          category="academic")


@handler("notify_students")
def _notify_students(payload: dict):
    from app.core.services import send_notification

    for uid in payload.get("user_ids", []):
        send_notification(uid, payload.get("title", "Notice"), payload.get("message", ""),
                          category=payload.get("category", "general"))


@handler("attendance_warning")
def _attendance_warning(payload: dict):
    from app.core.services import send_notification

    uid = payload.get("user_id")
    if uid:
        send_notification(uid, "Attendance shortage alert", payload.get("message", ""),
                          category="attendance")


@handler("fee_reminder")
def _fee_reminder(payload: dict):
    from app.core.services import send_notification

    uid = payload.get("user_id")
    if uid:
        send_notification(uid, "Fee payment reminder", payload.get("message", ""), category="fee")


@handler("provision_email")
def _provision_email(payload: dict):
    from app.core.services import provision_email
    from app.models.identity import User

    user = db.session.get(User, payload.get("user_id"))
    if user:
        provision_email(user, payload.get("account_type", "student"))


@handler("create_maintenance_ticket")
def _create_maintenance_ticket(payload: dict):
    from app.core.utils import generate_maintenance_number
    from app.models.infrastructure import MaintenanceTicket

    ticket = MaintenanceTicket(
        ticket_number=generate_maintenance_number(),
        title=payload.get("title", "Automated maintenance request"),
        category=payload.get("category", "general"),
        description=payload.get("description", ""),
        priority=payload.get("priority", "medium"),
        status="new",
    )
    db.session.add(ticket)


@handler("create_network_alert")
def _create_network_alert(payload: dict):
    from app.models.network import NetworkAlert

    db.session.add(NetworkAlert(
        device_id=payload.get("device_id"),
        severity=payload.get("severity", "warning"),
        message=payload.get("message", "Device offline"),
        metric=payload.get("metric"),
        value=payload.get("value"),
    ))


@handler("generate_hall_ticket")
def _generate_hall_ticket(payload: dict):
    from app.core.services import generate_hall_ticket

    generate_hall_ticket(payload["student_id"], payload["examination_id"])


@handler("publish_results")
def _publish_results(payload: dict):
    from app.models.examinations import Result

    Result.query.filter_by(examination_id=payload.get("examination_id"), is_deleted=False).update(
        {"is_published": True}
    )

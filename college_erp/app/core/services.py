"""Domain services containing the real business logic shared across modules.

These functions implement the calculations and multi-step workflows that the
specification requires (attendance %, grading, GPA/CGPA, fee settlement,
hall-ticket eligibility, timetable conflict detection, email provisioning).
"""
from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal

from flask import current_app

from app.core.audit import log_action
from app.extensions import db
from app.models.academics import Attendance, Employee, FacultySubject, Timetable
from app.models.examinations import ExamRegistration, ExamSubject, HallTicket, Mark, Result
from app.models.finance import Invoice, Payment, Receipt, StudentFeeAccount
from app.models.identity import User
from app.models.it_identity import EmailAccount
from app.models.notifications import Notification
from app.models.students import Student

# ---------------------------------------------------------------------------
# Grading scheme (10-point scale, configurable per institution)
# ---------------------------------------------------------------------------
DEFAULT_GRADE_SCALE = [
    (90, "O", 10),
    (80, "A+", 9),
    (70, "A", 8),
    (60, "B+", 7),
    (50, "B", 6),
    (45, "C", 5),
    (40, "P", 4),
    (0, "F", 0),
]

ATTENDED_STATUSES = {"present", "od", "late"}


def grade_for(percentage: float, scale=None) -> tuple[str, float]:
    scale = scale or DEFAULT_GRADE_SCALE
    for threshold, grade, points in scale:
        if percentage >= threshold:
            return grade, float(points)
    return "F", 0.0


# ---------------------------------------------------------------------------
# Attendance
# ---------------------------------------------------------------------------
def attendance_summary(student_id: int, subject_id: int | None = None, section_id: int | None = None) -> dict:
    query = Attendance.query.filter_by(student_id=student_id, is_deleted=False)
    if subject_id:
        query = query.filter_by(subject_id=subject_id)
    if section_id:
        query = query.filter_by(section_id=section_id)
    records = query.all()
    total = len(records)
    attended = sum(1 for r in records if r.status in ATTENDED_STATUSES)
    percent = round((attended / total) * 100, 2) if total else 0.0
    return {
        "total": total,
        "attended": attended,
        "absent": total - attended,
        "percent": percent,
        "eligible": percent >= current_app.config.get("ATTENDANCE_MIN_PERCENT", 75.0),
    }


def subject_wise_attendance(student_id: int) -> list[dict]:
    rows = (
        db.session.query(Attendance.subject_id)
        .filter(Attendance.student_id == student_id, Attendance.is_deleted.is_(False))
        .distinct()
        .all()
    )
    out = []
    for (subject_id,) in rows:
        if subject_id is None:
            continue
        summary = attendance_summary(student_id, subject_id)
        summary["subject_id"] = subject_id
        out.append(summary)
    return out


# ---------------------------------------------------------------------------
# Marks / results / GPA
# ---------------------------------------------------------------------------
def compute_result(student_id: int, subject_id: int, examination_id: int | None = None) -> Result:
    """Aggregate internal/external/practical marks into a Result row."""
    q = Mark.query.filter_by(student_id=student_id, subject_id=subject_id, is_deleted=False)
    if examination_id:
        q = q.filter_by(examination_id=examination_id)
    marks = q.all()

    internal = sum(Decimal(str(m.marks_obtained or 0)) for m in marks if m.assessment_type == "internal")
    external = sum(Decimal(str(m.marks_obtained or 0)) for m in marks if m.assessment_type == "external")
    practical = sum(Decimal(str(m.marks_obtained or 0)) for m in marks if m.assessment_type == "practical")
    total = internal + external + practical
    max_marks = max([m.max_marks or 100 for m in marks], default=100)
    percentage = float(total) / max_marks * 100 if max_marks else 0.0
    grade, points = grade_for(percentage)

    from app.models.institution import Subject
    subject = db.session.get(Subject, subject_id)
    credits = subject.credits if subject else 0

    result = Result.query.filter_by(
        student_id=student_id, subject_id=subject_id, examination_id=examination_id
    ).first()
    if not result:
        result = Result(student_id=student_id, subject_id=subject_id, examination_id=examination_id)
        db.session.add(result)

    result.internal_marks = internal
    result.external_marks = external
    result.practical_marks = practical
    result.total_marks = total
    result.max_marks = max_marks
    result.grade = grade
    result.grade_point = points
    result.credits = credits
    result.is_pass = percentage >= current_app.config.get("PASS_MARK_PERCENT", 40.0)
    return result


def compute_gpa(student_id: int, examination_id: int | None = None) -> dict:
    results = Result.query.filter_by(student_id=student_id, is_deleted=False)
    if examination_id:
        results = results.filter_by(examination_id=examination_id)
    results = results.all()
    total_credits = sum(r.credits or 0 for r in results)
    weighted = sum(float(r.grade_point or 0) * (r.credits or 0) for r in results)
    gpa = round(weighted / total_credits, 2) if total_credits else 0.0
    return {"gpa": gpa, "total_credits": total_credits, "subjects": len(results)}


def compute_cgpa(student_id: int) -> dict:
    """CGPA across all recorded results (cumulative)."""
    results = Result.query.filter_by(student_id=student_id, is_deleted=False).all()
    total_credits = sum(r.credits or 0 for r in results)
    weighted = sum(float(r.grade_point or 0) * (r.credits or 0) for r in results)
    cgpa = round(weighted / total_credits, 2) if total_credits else 0.0
    return {"cgpa": cgpa, "total_credits": total_credits}


# ---------------------------------------------------------------------------
# Fees
# ---------------------------------------------------------------------------
def fee_account(student_id: int) -> StudentFeeAccount:
    account = StudentFeeAccount.query.filter_by(student_id=student_id).first()
    if not account:
        account = StudentFeeAccount(student_id=student_id)
        db.session.add(account)
        db.session.flush()
    invoices = Invoice.query.filter_by(student_id=student_id, is_deleted=False).all()
    account.total_fee = sum(Decimal(str(i.amount or 0)) for i in invoices)
    account.total_paid = sum(Decimal(str(i.paid_amount or 0)) for i in invoices)
    account.balance = account.total_fee - account.total_paid - Decimal(str(account.total_concession or 0))
    account.is_cleared = account.balance <= 0
    return account


def record_payment(student_id: int, amount, method: str = "cash", invoice_id: int | None = None,
                   collected_by_id: int | None = None, transaction_ref: str | None = None,
                   remarks: str = "") -> Payment:
    """Record a fee payment inside a DB transaction and update the invoice."""
    from app.core.utils import generate_receipt_number

    amount = Decimal(str(amount))
    try:
        payment = Payment(
            receipt_number=generate_receipt_number(),
            student_id=student_id,
            invoice_id=invoice_id,
            amount=amount,
            method=method,
            transaction_ref=transaction_ref,
            paid_on=datetime.utcnow(),
            collected_by_id=collected_by_id,
            remarks=remarks,
            status="success",
        )
        db.session.add(payment)
        db.session.flush()

        receipt = Receipt(
            receipt_number=payment.receipt_number,
            payment_id=payment.id,
            student_id=student_id,
            amount=amount,
            issued_on=datetime.utcnow(),
        )
        db.session.add(receipt)

        if invoice_id:
            invoice = db.session.get(Invoice, invoice_id)
            if invoice:
                invoice.paid_amount = Decimal(str(invoice.paid_amount or 0)) + amount
                invoice.status = "paid" if invoice.paid_amount >= invoice.amount else "partial"

        fee_account(student_id)
        log_action("payment", "Payment", payment.id,
                   f"Payment of {amount} via {method}", commit=False)
        db.session.commit()
        return payment
    except Exception:
        db.session.rollback()
        raise


# ---------------------------------------------------------------------------
# Examination eligibility / hall tickets
# ---------------------------------------------------------------------------
def hall_ticket_eligibility(student_id: int, examination_id: int) -> dict:
    reasons: list[str] = []
    student = db.session.get(Student, student_id)
    if not student:
        return {"eligible": False, "reasons": ["Student not found"]}

    if student.lifecycle_status not in {"active", "admitted", "on_leave"}:
        reasons.append(f"Student status is '{student.lifecycle_status}'")

    registration = ExamRegistration.query.filter_by(
        student_id=student_id, examination_id=examination_id
    ).first()
    if not registration:
        reasons.append("Not registered for this examination")

    summary = attendance_summary(student_id)
    min_pct = current_app.config.get("ATTENDANCE_MIN_PERCENT", 75.0)
    if summary["percent"] < min_pct:
        reasons.append(f"Attendance {summary['percent']}% is below {min_pct}%")

    account = fee_account(student_id)
    if account.balance and account.balance > 0:
        # fee clearance is policy-driven; record as a soft reason
        reasons.append(f"Outstanding fee balance of {account.balance}")

    return {"eligible": len(reasons) == 0, "reasons": reasons, "attendance": summary["percent"]}


def generate_hall_ticket(student_id: int, examination_id: int) -> HallTicket:
    from app.core.security import secure_token
    from app.core.utils import generate_code

    eligibility = hall_ticket_eligibility(student_id, examination_id)
    ticket = HallTicket.query.filter_by(student_id=student_id, examination_id=examination_id).first()
    if not ticket:
        ticket = HallTicket(student_id=student_id, examination_id=examination_id)
        db.session.add(ticket)
    ticket.ticket_number = ticket.ticket_number or generate_code(HallTicket, "ticket_number", "HT", 6)
    ticket.qr_token = ticket.qr_token or secure_token(24)
    ticket.is_eligible = eligibility["eligible"]
    ticket.eligibility_notes = "; ".join(eligibility["reasons"])[:255]
    ticket.issued_on = date.today()
    db.session.commit()
    return ticket


# ---------------------------------------------------------------------------
# Timetable conflicts
# ---------------------------------------------------------------------------
def timetable_conflicts(section_id: int | None, employee_id: int | None, room_id: int | None,
                        period_id: int | None, day_of_week: int, academic_year_id: int | None,
                        exclude_id: int | None = None) -> list[str]:
    conflicts: list[str] = []
    base = Timetable.query.filter_by(is_deleted=False, day_of_week=day_of_week, period_id=period_id)
    if academic_year_id:
        base = base.filter_by(academic_year_id=academic_year_id)
    if exclude_id:
        base = base.filter(Timetable.id != exclude_id)

    if section_id and base.filter_by(section_id=section_id).first():
        conflicts.append("The section already has a class in this period.")
    if employee_id and base.filter_by(employee_id=employee_id).first():
        conflicts.append("The faculty member is already booked in this period.")
    if room_id and base.filter_by(room_id=room_id).first():
        conflicts.append("The room is already booked in this period.")
    return conflicts


# ---------------------------------------------------------------------------
# Digital identity / email provisioning
# ---------------------------------------------------------------------------
def provision_email(user: User, account_type: str = "student", provider: str = "institutional") -> EmailAccount:
    domain = current_app.config.get("DEFAULT_EMAIL_DOMAIN", "college.edu")
    base_local = (user.username or user.email.split("@")[0]).lower()
    local = base_local
    counter = 1
    while EmailAccount.query.filter_by(email_address=f"{local}@{domain}").first():
        counter += 1
        local = f"{base_local}{counter}"
    account = EmailAccount(
        user_id=user.id,
        email_address=f"{local}@{domain}",
        account_type=account_type,
        provider=provider,
        provisioned_on=date.today(),
        is_active=True,
    )
    db.session.add(account)
    db.session.flush()
    log_action("provision_email", "EmailAccount", account.id,
               f"Provisioned {account.email_address}", commit=False)
    return account


# ---------------------------------------------------------------------------
# Notifications
# ---------------------------------------------------------------------------
def send_notification(user_id: int | None, title: str, message: str,
                      channel: str = "in_app", category: str = "general",
                      reference_type: str | None = None, reference_id: int | None = None) -> Notification:
    note = Notification(
        recipient_user_id=user_id,
        channel=channel,
        category=category,
        title=title,
        message=message,
        delivery_status="sent",
        sent_at=datetime.utcnow(),
        reference_type=reference_type,
        reference_id=reference_id,
    )
    db.session.add(note)
    return note


def notify_role(role_code: str, title: str, message: str, **kwargs):
    from app.models.identity import Role

    role = Role.query.filter_by(code=role_code).first()
    if not role:
        return
    for user in role.users:
        send_notification(user.id, title, message, **kwargs)

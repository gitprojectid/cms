"""Student Information System: 360 profile, promotion, ID card, lifecycle."""
from flask import Blueprint, abort, flash, redirect, render_template, request, url_for

from app.core.audit import log_action
from app.core.rbac import current_user, login_required, permission_required
from app.core.services import (attendance_summary, compute_cgpa, fee_account,
                               subject_wise_attendance)
from app.extensions import db
from app.models.academics import Assignment, LeaveRequest, Submission
from app.models.examinations import HallTicket, Mark, Result
from app.models.finance import Invoice, Payment
from app.models.hostel import HostelAllocation
from app.models.library import LibraryTransaction
from app.models.students import Student, StudentStatusHistory
from app.models.transport import TransportAllocation

bp = Blueprint("student_360", __name__, url_prefix="/students")


@bp.route("/<int:student_id>/profile")
@login_required
@permission_required("students.view")
def profile(student_id):
    student = db.session.get(Student, student_id)
    if not student or student.is_deleted:
        abort(404)
    attendance = attendance_summary(student.id)
    subject_attendance = subject_wise_attendance(student.id)
    results = Result.query.filter_by(student_id=student.id, is_deleted=False).all()
    marks = Mark.query.filter_by(student_id=student.id, is_deleted=False).all()
    invoices = Invoice.query.filter_by(student_id=student.id, is_deleted=False).all()
    payments = Payment.query.filter_by(student_id=student.id, is_deleted=False).order_by(Payment.id.desc()).all()
    account = fee_account(student.id)
    hall_tickets = HallTicket.query.filter_by(student_id=student.id, is_deleted=False).all()
    hostel = HostelAllocation.query.filter_by(student_id=student.id, status="active").first()
    transport = TransportAllocation.query.filter_by(student_id=student.id, status="active").first()
    library = LibraryTransaction.query.filter_by(student_id=student.id, is_deleted=False).order_by(
        LibraryTransaction.id.desc()).limit(10).all()
    leaves = LeaveRequest.query.filter_by(student_id=student.id, is_deleted=False).order_by(
        LeaveRequest.id.desc()).limit(10).all()
    cgpa = compute_cgpa(student.id)
    return render_template("students/profile.html", student=student, attendance=attendance,
                           subject_attendance=subject_attendance, results=results, marks=marks,
                           invoices=invoices, payments=payments, account=account,
                           hall_tickets=hall_tickets, hostel=hostel, transport=transport,
                           library=library, leaves=leaves, cgpa=cgpa)


@bp.route("/<int:student_id>/promote", methods=["POST"])
@login_required
@permission_required("students.edit")
def promote(student_id):
    student = db.session.get(Student, student_id)
    if not student:
        abort(404)
    max_sem = student.course.total_semesters if student.course else 8
    if student.current_semester >= max_sem:
        # graduate
        from datetime import date
        student.lifecycle_status = "graduated"
        student.graduation_date = date.today()
        db.session.add(StudentStatusHistory(student_id=student.id, from_status="active",
                                            to_status="graduated",
                                            reason="Completed final semester",
                                            changed_by_id=current_user().id))
        log_action("graduate", "Student", student.id, "Student graduated", commit=False)
        db.session.commit()
        flash("Student has graduated and moved to alumni lifecycle.", "success")
        return redirect(url_for("student_360.profile", student_id=student.id))

    old_sem = student.current_semester
    student.current_semester = old_sem + 1
    student.current_year = (old_sem + 1 + 1) // 2
    db.session.add(StudentStatusHistory(student_id=student.id, from_status=f"sem{old_sem}",
                                        to_status=f"sem{student.current_semester}",
                                        reason="Promotion", changed_by_id=current_user().id))
    log_action("promote", "Student", student.id, f"Promoted to semester {student.current_semester}", commit=False)
    db.session.commit()
    flash(f"Student promoted to semester {student.current_semester}.", "success")
    return redirect(url_for("student_360.profile", student_id=student.id))


@bp.route("/<int:student_id>/status", methods=["POST"])
@login_required
@permission_required("students.edit")
def change_status(student_id):
    student = db.session.get(Student, student_id)
    if not student:
        abort(404)
    new_status = request.form.get("lifecycle_status")
    reason = request.form.get("reason", "")
    old = student.lifecycle_status
    student.lifecycle_status = new_status
    db.session.add(StudentStatusHistory(student_id=student.id, from_status=old, to_status=new_status,
                                        reason=reason, changed_by_id=current_user().id))
    log_action("status_change", "Student", student.id, f"{old} -> {new_status}", commit=False)
    db.session.commit()
    flash("Student lifecycle status updated.", "success")
    return redirect(url_for("student_360.profile", student_id=student.id))


@bp.route("/<int:student_id>/id-card")
@login_required
@permission_required("students.view")
def id_card(student_id):
    student = db.session.get(Student, student_id)
    if not student:
        abort(404)
    from app.core.security import secure_token
    return render_template("students/id_card.html", student=student,
                           verify_token=secure_token(12))

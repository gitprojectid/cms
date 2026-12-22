"""Role-based self-service portal.

Each authenticated user is routed to the workspace that matches their role:

* student  -> attendance, results/CGPA, fees, timetable, hall tickets, library, leave
* parent   -> read-only view of each linked child
* faculty  -> their allocated classes, workload and examination duties
* staff    -> redirect to the operations dashboard

Nothing is mocked: every panel is assembled from live database queries and is
scoped to the signed-in user.
"""
from datetime import date

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for

from app.core.rbac import current_user, login_required
from app.core.services import (attendance_summary, compute_cgpa, fee_account,
                               subject_wise_attendance)
from app.extensions import db
from app.models.academics import Attendance, FacultySubject, LeaveRequest, Timetable
from app.models.examinations import ExamRegistration, HallTicket, Result
from app.models.finance import Invoice, Payment
from app.models.hostel import HostelAllocation
from app.models.library import LibraryTransaction
from app.models.notifications import Notification
from app.models.students import Student, StudentGuardian
from app.models.transport import TransportAllocation

bp = Blueprint("portal", __name__, url_prefix="/portal")


def _student_panel(student):
    attendance = attendance_summary(student.id)
    results = Result.query.filter_by(student_id=student.id, is_deleted=False).all()
    account = fee_account(student.id)
    db.session.commit()
    invoices = Invoice.query.filter_by(student_id=student.id, is_deleted=False).all()
    payments = Payment.query.filter_by(student_id=student.id, is_deleted=False).order_by(
        Payment.id.desc()).limit(10).all()
    timetable = Timetable.query.filter_by(section_id=student.section_id, is_deleted=False).all() \
        if student.section_id else []
    tickets = HallTicket.query.filter_by(student_id=student.id, is_deleted=False).all()
    library = LibraryTransaction.query.filter_by(student_id=student.id, is_deleted=False).order_by(
        LibraryTransaction.id.desc()).limit(5).all()
    leaves = LeaveRequest.query.filter_by(student_id=student.id, is_deleted=False).order_by(
        LeaveRequest.id.desc()).limit(5).all()
    hostel = HostelAllocation.query.filter_by(student_id=student.id, status="active").first()
    transport = TransportAllocation.query.filter_by(student_id=student.id, status="active").first()
    exams = ExamRegistration.query.filter_by(student_id=student.id, is_deleted=False).all()
    return dict(attendance=attendance, results=results, account=account, invoices=invoices,
                payments=payments, timetable=timetable, tickets=tickets, library=library,
                leaves=leaves, hostel=hostel, transport=transport, exams=exams,
                cgpa=compute_cgpa(student.id),
                subject_attendance=subject_wise_attendance(student.id))


@bp.route("/")
@login_required
def home():
    user = current_user()

    if user.has_role("student") and user.student:
        return render_template("portal/student.html", student=user.student,
                               panel=_student_panel(user.student))

    if user.has_role("parent"):
        children = (StudentGuardian.query.filter_by(user_id=user.id, is_deleted=False).all())
        return render_template("portal/parent.html", children=children)

    if user.has_role("faculty") and user.employee:
        employee = user.employee
        allocations = FacultySubject.query.filter_by(employee_id=employee.id, is_deleted=False).all()
        timetable = Timetable.query.filter_by(employee_id=employee.id, is_deleted=False).all()
        return render_template("portal/faculty.html", employee=employee,
                               allocations=allocations, timetable=timetable)

    # administrative / staff users land on the analytics dashboard
    return redirect(url_for("dashboard.index"))


@bp.route("/child/<int:student_id>")
@login_required
def child(student_id):
    """Parent view of one linked child (enforces the guardian relationship)."""
    user = current_user()
    link = StudentGuardian.query.filter_by(user_id=user.id, student_id=student_id,
                                           is_deleted=False).first()
    if not link and not user.has_permission("students.view"):
        abort(403, description="You are not linked to this student.")
    student = db.session.get(Student, student_id)
    if not student:
        abort(404)
    return render_template("portal/child.html", student=student, panel=_student_panel(student))


@bp.route("/leave", methods=["POST"])
@login_required
def apply_leave():
    user = current_user()
    leave = LeaveRequest(
        user_id=user.id,
        student_id=user.student.id if user.student else None,
        employee_id=user.employee.id if user.employee else None,
        leave_type=request.form.get("leave_type", "casual"),
        from_date=request.form.get("from_date") or None,
        to_date=request.form.get("to_date") or None,
        reason=request.form.get("reason"),
        status="pending",
    )
    db.session.add(leave)
    db.session.commit()
    flash("Leave request submitted for approval.", "success")
    return redirect(url_for("portal.home"))


@bp.route("/notifications")
@login_required
def notifications():
    user = current_user()
    notes = Notification.query.filter_by(recipient_user_id=user.id, is_deleted=False).order_by(
        Notification.id.desc()).all()
    return render_template("portal/notifications.html", notes=notes)

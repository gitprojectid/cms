"""Role-aware central administration dashboard with live statistics."""
from datetime import date

from flask import Blueprint, jsonify, render_template
from sqlalchemy import func

from app.core.rbac import current_user, login_required
from app.extensions import db
from app.models.academics import Attendance, Employee
from app.models.examinations import ExamRegistration, Examination, Result
from app.models.finance import Invoice, Payment
from app.models.hostel import HostelAllocation, HostelRoom
from app.models.infrastructure import Laboratory, MaintenanceTicket
from app.models.institution import Course, Department, Subject
from app.models.library import LibraryTransaction
from app.models.network import NetworkDevice
from app.models.notifications import HelpdeskTicket
from app.models.placement import PlacementApplication
from app.models.students import Student
from app.models.transport import TransportAllocation

bp = Blueprint("dashboard", __name__, url_prefix="/dashboard")


def _stats() -> dict:
    total_students = Student.active().count()
    total_faculty = Employee.active().filter_by(is_teaching=True).count()
    total_staff = Employee.active().filter_by(is_teaching=False).count()
    departments = Department.active().count()
    courses = Course.active().count()
    subjects = Subject.active().count()

    att_total = Attendance.query.filter_by(is_deleted=False).count()
    att_present = Attendance.query.filter(
        Attendance.is_deleted.is_(False),
        Attendance.status.in_(["present", "od", "late"]),
    ).count()
    attendance_pct = round(att_present / att_total * 100, 2) if att_total else 0.0

    results = Result.query.filter_by(is_deleted=False).all()
    pass_count = sum(1 for r in results if r.is_pass)
    pass_pct = round(pass_count / len(results) * 100, 2) if results else 0.0

    collected = db.session.query(func.coalesce(func.sum(Payment.amount), 0)).filter(
        Payment.is_deleted.is_(False), Payment.status == "success").scalar() or 0
    billed = db.session.query(func.coalesce(func.sum(Invoice.amount), 0)).filter(
        Invoice.is_deleted.is_(False)).scalar() or 0
    paid = db.session.query(func.coalesce(func.sum(Invoice.paid_amount), 0)).filter(
        Invoice.is_deleted.is_(False)).scalar() or 0
    pending_fees = float(billed) - float(paid)

    total_beds = db.session.query(func.coalesce(func.sum(HostelRoom.capacity), 0)).scalar() or 0
    occupied_beds = db.session.query(func.coalesce(func.sum(HostelRoom.occupied_beds), 0)).scalar() or 0
    hostel_pct = round(occupied_beds / total_beds * 100, 2) if total_beds else 0.0

    transport_users = TransportAllocation.active().count()
    labs = Laboratory.active().count()
    open_maintenance = MaintenanceTicket.query.filter(
        MaintenanceTicket.is_deleted.is_(False),
        MaintenanceTicket.status.notin_(["resolved", "closed"])).count()
    open_tickets = HelpdeskTicket.query.filter(
        HelpdeskTicket.is_deleted.is_(False),
        HelpdeskTicket.status.notin_(["resolved", "closed"])).count()
    devices_total = NetworkDevice.active().count()
    devices_online = NetworkDevice.active().filter_by(status="online").count()
    pending_exam_regs = ExamRegistration.query.filter_by(is_deleted=False, is_eligible=False).count()
    placed = PlacementApplication.query.filter(
        PlacementApplication.is_deleted.is_(False),
        PlacementApplication.status.in_(["selected", "offered"])).count()
    library_active = LibraryTransaction.query.filter_by(is_deleted=False, status="issued").count()
    upcoming_exams = Examination.query.filter(
        Examination.is_deleted.is_(False), Examination.start_date >= date.today()).count()

    return {
        "total_students": total_students,
        "total_faculty": total_faculty,
        "total_staff": total_staff,
        "departments": departments,
        "courses": courses,
        "subjects": subjects,
        "attendance_pct": attendance_pct,
        "pass_pct": pass_pct,
        "collected": float(collected),
        "pending_fees": pending_fees,
        "hostel_pct": hostel_pct,
        "transport_users": transport_users,
        "labs": labs,
        "open_maintenance": open_maintenance,
        "open_tickets": open_tickets,
        "devices_total": devices_total,
        "devices_online": devices_online,
        "pending_exam_regs": pending_exam_regs,
        "placed": placed,
        "library_active": library_active,
        "upcoming_exams": upcoming_exams,
    }


@bp.route("/")
@login_required
def index():
    user = current_user()
    stats = _stats()
    return render_template("dashboard/index.html", stats=stats, user=user)


@bp.route("/stats")
@login_required
def stats_json():
    """Feeds the Chart.js widgets with real aggregated data."""
    dept_rows = (
        db.session.query(Department.name, func.count(Student.id))
        .outerjoin(Student, Student.department_id == Department.id)
        .filter(Department.is_deleted.is_(False))
        .group_by(Department.id)
        .all()
    )
    fee_rows = (
        db.session.query(func.strftime("%Y-%m", Payment.paid_on), func.sum(Payment.amount))
        .filter(Payment.is_deleted.is_(False), Payment.status == "success")
        .group_by(func.strftime("%Y-%m", Payment.paid_on))
        .order_by(func.strftime("%Y-%m", Payment.paid_on))
        .all()
    )
    attendance_rows = (
        db.session.query(Student.current_semester, func.count(Attendance.id))
        .join(Attendance, Attendance.student_id == Student.id)
        .filter(Attendance.is_deleted.is_(False))
        .group_by(Student.current_semester)
        .all()
    )
    return jsonify({
        "summary": _stats(),
        "students_by_department": {"labels": [r[0] for r in dept_rows], "values": [r[1] for r in dept_rows]},
        "fees_by_month": {"labels": [r[0] or "n/a" for r in fee_rows],
                          "values": [float(r[1] or 0) for r in fee_rows]},
        "attendance_by_semester": {"labels": [f"Sem {r[0]}" for r in attendance_rows],
                                   "values": [r[1] for r in attendance_rows]},
    })


@bp.route("/department/<int:dept_id>")
@login_required
def department_drilldown(dept_id):
    """Navigate from an institution statistic to its underlying records."""
    department = db.session.get(Department, dept_id)
    if not department:
        from flask import abort
        abort(404)
    students = Student.active().filter_by(department_id=dept_id).limit(200).all()
    return render_template("dashboard/department.html", department=department, students=students)

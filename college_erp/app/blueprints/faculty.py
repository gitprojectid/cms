"""Faculty portal: assigned classes, workload and quick actions."""
from flask import Blueprint, flash, redirect, render_template, request, url_for

from app.core.rbac import current_user, login_required, permission_required
from app.extensions import db
from app.models.academics import (Attendance, Employee, FacultySubject, Timetable,
                                  TimetablePeriod)
from app.models.examinations import ExaminerAllocation

bp = Blueprint("faculty_ops", __name__, url_prefix="/faculty")


@bp.route("/dashboard")
@login_required
@permission_required("faculty.view")
def dashboard():
    employee = current_user().employee
    allocations = []
    timetable = []
    workload_hours = 0
    duties = []
    if employee:
        allocations = FacultySubject.query.filter_by(employee_id=employee.id, is_deleted=False).all()
        timetable = Timetable.query.filter_by(employee_id=employee.id, is_deleted=False).all()
        workload_hours = len(timetable)
        duties = ExaminerAllocation.query.filter_by(examiner_id=employee.id, is_deleted=False).all()
    return render_template("faculty/dashboard.html", employee=employee, allocations=allocations,
                           timetable=timetable, workload_hours=workload_hours,
                           max_hours=employee.max_weekly_hours if employee else 0, duties=duties)


@bp.route("/workload")
@login_required
@permission_required("faculty.view")
def workload():
    rows = []
    for emp in Employee.active().filter_by(is_teaching=True).all():
        hours = Timetable.query.filter_by(employee_id=emp.id, is_deleted=False).count()
        rows.append({"employee": emp, "hours": hours,
                     "overloaded": hours > (emp.max_weekly_hours or 18)})
    rows.sort(key=lambda r: r["hours"], reverse=True)
    return render_template("faculty/workload.html", rows=rows)

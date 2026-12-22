"""JSON REST API and machine-readable OpenAPI description.

The API is a thin, permission-checked layer over the same services the HTML
views use. Every endpoint requires an authenticated session (or API token in a
production deployment) and honours the caller's RBAC permissions, so the API
cannot be used to bypass the UI's authorisation rules.
"""
from datetime import date

from flask import Blueprint, jsonify, render_template, request, session

from app.core.rbac import current_user, login_required, permission_required
from app.core.services import (attendance_summary, compute_cgpa, compute_gpa,
                               fee_account, hall_ticket_eligibility,
                               subject_wise_attendance)
from app.extensions import db
from app.models.academics import Attendance, Employee
from app.models.examinations import Examination, Result
from app.models.finance import Invoice, Payment
from app.models.institution import Course, Department, Subject
from app.models.notifications import Notification
from app.models.students import Student

bp = Blueprint("api", __name__, url_prefix="/api")


def _ok(data, **meta):
    payload = {"success": True, "data": data}
    if meta:
        payload["meta"] = meta
    return jsonify(payload)


def _err(message, status=400):
    return jsonify({"success": False, "error": message}), status


@bp.route("/health")
def health():
    """Liveness probe used by monitoring and the deployment pipeline."""
    db.session.execute(db.text("SELECT 1"))
    return _ok({"status": "ok", "database": "reachable", "time": date.today().isoformat()})


@bp.route("/me")
@login_required
def me():
    user = current_user()
    return _ok({
        "id": user.id,
        "username": user.username,
        "full_name": user.full_name,
        "email": user.email,
        "roles": sorted(user.role_codes),
        "permissions": sorted(user.permission_codes()),
        "is_superuser": user.is_superuser,
    })


@bp.route("/students")
@login_required
@permission_required("students.view")
def students():
    query = Student.active()
    department_id = request.args.get("department_id")
    course_id = request.args.get("course_id")
    if department_id:
        query = query.filter_by(department_id=int(department_id))
    if course_id:
        query = query.filter_by(course_id=int(course_id))
    limit = min(200, int(request.args.get("limit", 50)))
    offset = max(0, int(request.args.get("offset", 0)))
    total = query.count()
    rows = query.order_by(Student.id).offset(offset).limit(limit).all()
    return _ok([{
        "id": s.id, "admission_number": s.admission_number, "full_name": s.full_name,
        "department_id": s.department_id, "course_id": s.course_id,
        "semester": s.current_semester, "status": s.lifecycle_status,
    } for s in rows], total=total, limit=limit, offset=offset)


@bp.route("/students/<int:student_id>")
@login_required
@permission_required("students.view")
def student_detail(student_id):
    student = db.session.get(Student, student_id)
    if not student or student.is_deleted:
        return _err("Student not found", 404)
    return _ok({
        "id": student.id, "admission_number": student.admission_number,
        "full_name": student.full_name, "email": student.email, "phone": student.phone,
        "department": student.department.name if student.department else None,
        "course": student.course.name if student.course else None,
        "semester": student.current_semester, "status": student.lifecycle_status,
    })


@bp.route("/students/<int:student_id>/attendance")
@login_required
@permission_required("attendance.view")
def student_attendance(student_id):
    if not db.session.get(Student, student_id):
        return _err("Student not found", 404)
    return _ok({"overall": attendance_summary(student_id),
                "subjects": subject_wise_attendance(student_id)})


@bp.route("/students/<int:student_id>/fees")
@login_required
@permission_required("fees.view")
def student_fees(student_id):
    if not db.session.get(Student, student_id):
        return _err("Student not found", 404)
    account = fee_account(student_id)
    db.session.commit()
    invoices = Invoice.query.filter_by(student_id=student_id, is_deleted=False).all()
    return _ok({
        "total_fee": float(account.total_fee or 0),
        "total_paid": float(account.total_paid or 0),
        "balance": float(account.balance or 0),
        "is_cleared": account.is_cleared,
        "invoices": [{"number": i.invoice_number, "amount": float(i.amount or 0),
                      "paid": float(i.paid_amount or 0), "status": i.status} for i in invoices],
    })


@bp.route("/students/<int:student_id>/results")
@login_required
@permission_required("results.view")
def student_results(student_id):
    if not db.session.get(Student, student_id):
        return _err("Student not found", 404)
    results = Result.query.filter_by(student_id=student_id, is_deleted=False).all()
    return _ok({
        "gpa": compute_gpa(student_id), "cgpa": compute_cgpa(student_id),
        "results": [{"subject": r.subject.code if r.subject else None,
                     "total": float(r.total_marks or 0), "grade": r.grade,
                     "credits": r.credits, "is_pass": r.is_pass} for r in results],
    })


@bp.route("/students/<int:student_id>/eligibility/<int:exam_id>")
@login_required
@permission_required("examinations.view")
def eligibility(student_id, exam_id):
    return _ok(hall_ticket_eligibility(student_id, exam_id))


@bp.route("/examinations")
@login_required
@permission_required("examinations.view")
def examinations():
    rows = Examination.active().order_by(Examination.id.desc()).all()
    return _ok([{"id": e.id, "name": e.name, "type": e.exam_type,
                 "start_date": e.start_date.isoformat() if e.start_date else None,
                 "published": e.is_published} for e in rows])


@bp.route("/departments")
@login_required
@permission_required("academics.view")
def departments():
    rows = Department.active().all()
    return _ok([{"id": d.id, "code": d.code, "name": d.name} for d in rows])


@bp.route("/summary")
@login_required
@permission_required("dashboard.view")
def summary():
    from app.models.academics import Attendance as Att
    total_students = Student.active().count()
    total_faculty = Employee.active().filter_by(is_teaching=True).count()
    total_subjects = Subject.active().count()
    total_courses = Course.active().count()
    att_total = Att.query.filter_by(is_deleted=False).count()
    att_present = Att.query.filter(Att.is_deleted.is_(False),
                                   Att.status.in_(["present", "od", "late"])).count()
    return _ok({
        "students": total_students, "faculty": total_faculty,
        "subjects": total_subjects, "courses": total_courses,
        "attendance_percent": round(att_present / att_total * 100, 2) if att_total else 0,
    })


# ---------------------------------------------------------------------------
# OpenAPI description + interactive docs
# ---------------------------------------------------------------------------
OPENAPI = {
    "openapi": "3.0.3",
    "info": {"title": "College ERP API", "version": "1.0.0",
             "description": "Permission-checked REST API for the College ERP. "
                            "Authenticate by signing in to the web UI (session cookie)."},
    "servers": [{"url": "/api"}],
    "paths": {
        "/health": {"get": {"summary": "Service health", "responses": {"200": {"description": "OK"}}}},
        "/me": {"get": {"summary": "Current user + roles + permissions", "responses": {"200": {"description": "OK"}}}},
        "/summary": {"get": {"summary": "Institution KPI summary", "responses": {"200": {"description": "OK"}}}},
        "/students": {"get": {"summary": "List students",
                              "parameters": [
                                  {"name": "department_id", "in": "query", "schema": {"type": "integer"}},
                                  {"name": "course_id", "in": "query", "schema": {"type": "integer"}},
                                  {"name": "limit", "in": "query", "schema": {"type": "integer"}},
                                  {"name": "offset", "in": "query", "schema": {"type": "integer"}}],
                              "responses": {"200": {"description": "OK"}}}},
        "/students/{id}": {"get": {"summary": "Student detail",
                                   "parameters": [{"name": "id", "in": "path", "required": True,
                                                   "schema": {"type": "integer"}}],
                                   "responses": {"200": {"description": "OK"}}}},
        "/students/{id}/attendance": {"get": {"summary": "Student attendance summary",
                                              "parameters": [{"name": "id", "in": "path", "required": True,
                                                              "schema": {"type": "integer"}}],
                                              "responses": {"200": {"description": "OK"}}}},
        "/students/{id}/fees": {"get": {"summary": "Student fee ledger",
                                        "parameters": [{"name": "id", "in": "path", "required": True,
                                                        "schema": {"type": "integer"}}],
                                        "responses": {"200": {"description": "OK"}}}},
        "/students/{id}/results": {"get": {"summary": "Student results, GPA and CGPA",
                                           "parameters": [{"name": "id", "in": "path", "required": True,
                                                           "schema": {"type": "integer"}}],
                                           "responses": {"200": {"description": "OK"}}}},
        "/examinations": {"get": {"summary": "List examinations", "responses": {"200": {"description": "OK"}}}},
        "/departments": {"get": {"summary": "List departments", "responses": {"200": {"description": "OK"}}}},
    },
}


@bp.route("/openapi.json")
def openapi():
    return jsonify(OPENAPI)


@bp.route("/docs")
def docs():
    return render_template("api/docs.html", spec_url="/api/openapi.json")

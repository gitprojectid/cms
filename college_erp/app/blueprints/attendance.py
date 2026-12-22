"""Attendance management: bulk entry, reports and shortage alerts."""
from datetime import date

from flask import Blueprint, flash, redirect, render_template, request, url_for

from app.core.audit import log_action
from app.core.events import emit
from app.core.rbac import current_user, login_required, permission_required
from app.core.services import attendance_summary, send_notification, subject_wise_attendance
from app.extensions import db
from app.models.academics import Attendance, TimetablePeriod
from app.models.institution import Section, Subject
from app.models.students import Student

bp = Blueprint("attendance_ops", __name__, url_prefix="/attendance")


@bp.route("/entry", methods=["GET", "POST"])
@login_required
@permission_required("attendance.create")
def entry():
    sections = Section.active().all()
    subjects = Subject.active().order_by(Subject.code).all()
    periods = TimetablePeriod.active().order_by(TimetablePeriod.order).all()

    selected_section = request.values.get("section_id")
    selected_subject = request.values.get("subject_id")
    selected_period = request.values.get("period_id")
    att_date = request.values.get("attendance_date") or date.today().isoformat()

    students = []
    if selected_section:
        students = Student.active().filter_by(section_id=int(selected_section)).order_by(
            Student.roll_number, Student.full_name).all()

    if request.method == "POST" and request.form.get("save") == "1":
        saved = 0
        for student in students:
            status = request.form.get(f"status_{student.id}")
            if not status:
                continue
            record = Attendance.query.filter_by(
                student_id=student.id,
                subject_id=int(selected_subject) if selected_subject else None,
                attendance_date=date.fromisoformat(att_date),
                period_id=int(selected_period) if selected_period else None,
            ).first()
            if not record:
                record = Attendance(student_id=student.id,
                                    subject_id=int(selected_subject) if selected_subject else None,
                                    section_id=int(selected_section),
                                    attendance_date=date.fromisoformat(att_date),
                                    period_id=int(selected_period) if selected_period else None,
                                    method=request.form.get("method", "manual"),
                                    employee_id=current_user().employee.id if current_user().employee else None)
                db.session.add(record)
            record.status = status
            saved += 1
        log_action("create", "Attendance", None, f"Marked attendance for {saved} students on {att_date}", commit=False)
        db.session.commit()
        # automation: notify students with shortages
        for student in students:
            summary = attendance_summary(student.id)
            if summary["total"] >= 3 and summary["percent"] < 75 and student.user_id:
                emit("attendance_warning", {"user_id": student.user_id,
                                            "message": f"Your attendance is {summary['percent']}%."})
        flash(f"Attendance saved for {saved} students.", "success")
        return redirect(url_for("attendance_ops.entry", section_id=selected_section,
                                subject_id=selected_subject, period_id=selected_period,
                                attendance_date=att_date))

    existing = {}
    if students:
        records = Attendance.query.filter_by(
            attendance_date=date.fromisoformat(att_date),
            section_id=int(selected_section) if selected_section else None,
        ).all()
        existing = {r.student_id: r.status for r in records}

    return render_template("attendance/entry.html", sections=sections, subjects=subjects,
                           periods=periods, students=students, selected_section=selected_section,
                           selected_subject=selected_subject, selected_period=selected_period,
                           att_date=att_date, existing=existing)


@bp.route("/student/<int:student_id>")
@login_required
@permission_required("attendance.view")
def student_report(student_id):
    student = db.session.get(Student, student_id)
    if not student:
        from flask import abort
        abort(404)
    return render_template("attendance/student_report.html", student=student,
                           summary=attendance_summary(student.id),
                           subject_attendance=subject_wise_attendance(student.id))


@bp.route("/shortages")
@login_required
@permission_required("attendance.view")
def shortages():
    min_pct = 75.0
    rows = []
    for student in Student.active().filter(Student.lifecycle_status.in_(["active", "admitted"])).all():
        summary = attendance_summary(student.id)
        if summary["total"] and summary["percent"] < min_pct:
            rows.append({"student": student, "summary": summary})
    rows.sort(key=lambda r: r["summary"]["percent"])
    return render_template("attendance/shortages.html", rows=rows, min_pct=min_pct)


@bp.route("/notify-shortages", methods=["POST"])
@login_required
@permission_required("attendance.edit")
def notify_shortages():
    notified = 0
    for student in Student.active().all():
        summary = attendance_summary(student.id)
        if summary["total"] and summary["percent"] < 75 and student.user_id:
            send_notification(student.user_id, "Attendance shortage",
                              f"Your attendance is {summary['percent']}%, below the 75% requirement.",
                              category="attendance")
            notified += 1
    db.session.commit()
    flash(f"Shortage notifications sent to {notified} students.", "success")
    return redirect(url_for("attendance_ops.shortages"))

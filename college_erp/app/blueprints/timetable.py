"""Timetable management with conflict detection and printable output."""
from flask import Blueprint, abort, flash, redirect, render_template, request, url_for

from app.core.audit import log_action
from app.core.rbac import current_user, login_required, permission_required
from app.core.services import timetable_conflicts
from app.extensions import db
from app.models.academics import (Employee, FacultySubject,
                                  Timetable, TimetablePeriod)
from app.models.institution import AcademicYear, Room, Section, Subject

bp = Blueprint("timetable_ops", __name__, url_prefix="/timetable")

DAYS = [(1, "Monday"), (2, "Tuesday"), (3, "Wednesday"), (4, "Thursday"),
        (5, "Friday"), (6, "Saturday")]


@bp.route("/builder")
@login_required
@permission_required("timetable.view")
def builder():
    sections = Section.active().all()
    section_id = request.args.get("section_id") or (sections[0].id if sections else None)
    periods = TimetablePeriod.active().order_by(TimetablePeriod.order).all()
    entries = []
    grid = {}
    if section_id:
        entries = Timetable.query.filter_by(section_id=int(section_id), is_deleted=False).all()
        for e in entries:
            grid[(e.day_of_week, e.period_id)] = e
    return render_template("timetable/builder.html", sections=sections, section_id=int(section_id) if section_id else None,
                           periods=periods, days=DAYS, grid=grid, entries=entries,
                           subjects=Subject.active().order_by(Subject.code).all(),
                           employees=Employee.active().filter_by(is_teaching=True).all(),
                           rooms=Room.active().all(),
                           academic_years=AcademicYear.active().all())


@bp.route("/add", methods=["POST"])
@login_required
@permission_required("timetable.create")
def add():
    section_id = int(request.form["section_id"])
    subject_id = int(request.form["subject_id"])
    employee_id = int(request.form["employee_id"]) if request.form.get("employee_id") else None
    room_id = int(request.form["room_id"]) if request.form.get("room_id") else None
    period_id = int(request.form["period_id"])
    day = int(request.form["day_of_week"])
    year_id = int(request.form["academic_year_id"]) if request.form.get("academic_year_id") else None

    conflicts = timetable_conflicts(section_id, employee_id, room_id, period_id, day, year_id)
    if conflicts:
        for c in conflicts:
            flash(c, "danger")
        return redirect(url_for("timetable_ops.builder", section_id=section_id))

    entry = Timetable(section_id=section_id, subject_id=subject_id, employee_id=employee_id,
                      room_id=room_id, period_id=period_id, day_of_week=day,
                      academic_year_id=year_id, is_lab=request.form.get("is_lab") == "on",
                      created_by_id=current_user().id)
    db.session.add(entry)
    log_action("create", "Timetable", None, "Timetable entry added", commit=False)
    db.session.commit()
    flash("Timetable entry added.", "success")
    return redirect(url_for("timetable_ops.builder", section_id=section_id))


@bp.route("/<int:entry_id>/delete", methods=["POST"])
@login_required
@permission_required("timetable.delete")
def delete(entry_id):
    entry = db.session.get(Timetable, entry_id)
    if not entry:
        abort(404)
    section_id = entry.section_id
    entry.soft_delete()
    flash("Timetable entry removed.", "info")
    return redirect(url_for("timetable_ops.builder", section_id=section_id))


@bp.route("/print/<int:section_id>")
@login_required
@permission_required("timetable.view")
def print_view(section_id):
    section = db.session.get(Section, section_id)
    if not section:
        abort(404)
    periods = TimetablePeriod.active().order_by(TimetablePeriod.order).all()
    grid = {}
    for e in Timetable.query.filter_by(section_id=section_id, is_deleted=False).all():
        grid[(e.day_of_week, e.period_id)] = e
    return render_template("timetable/print.html", section=section, periods=periods, days=DAYS, grid=grid)

"""Placement and career development dashboard."""
from flask import Blueprint, render_template
from sqlalchemy import func

from app.core.rbac import login_required, permission_required
from app.extensions import db
from app.models.institution import Department
from app.models.placement import (Company, Internship, PlacementApplication,
                                  PlacementDrive)
from app.models.students import Student

bp = Blueprint("placement_ops", __name__, url_prefix="/placement")


@bp.route("/dashboard")
@login_required
@permission_required("placement.view")
def dashboard():
    companies = Company.active().count()
    drives = PlacementDrive.active().count()
    selected = PlacementApplication.query.filter(
        PlacementApplication.is_deleted.is_(False),
        PlacementApplication.status.in_(["selected", "offered"])).count()
    internships = Internship.active().count()
    by_dept = (
        db.session.query(Department.name, func.count(PlacementApplication.id))
        .join(Student, Student.department_id == Department.id)
        .join(PlacementApplication, PlacementApplication.student_id == Student.id)
        .filter(PlacementApplication.status.in_(["selected", "offered"]))
        .group_by(Department.id).all()
    )
    top = PlacementApplication.query.filter(
        PlacementApplication.is_deleted.is_(False),
        PlacementApplication.offer_package_lpa > 0).order_by(
        PlacementApplication.offer_package_lpa.desc()).limit(10).all()
    return render_template("placement/dashboard.html", companies=companies, drives=drives,
                           selected=selected, internships=internships,
                           by_dept=by_dept, top=top)

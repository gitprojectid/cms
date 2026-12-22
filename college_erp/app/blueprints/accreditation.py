"""Accreditation and institutional quality dashboard."""
from flask import Blueprint, render_template
from sqlalchemy import func

from app.core.rbac import login_required, permission_required
from app.extensions import db
from app.models.accreditation import AccreditationBody, AccreditationRecord

bp = Blueprint("accreditation_ops", __name__, url_prefix="/accreditation")


@bp.route("/dashboard")
@login_required
@permission_required("accreditation.view")
def dashboard():
    bodies = AccreditationBody.active().all()
    total = AccreditationRecord.active().count()
    approved = AccreditationRecord.active().filter_by(status="approved").count()
    pending = AccreditationRecord.active().filter_by(status="pending").count()
    by_body = db.session.query(AccreditationBody.name, func.count(AccreditationRecord.id)).outerjoin(
        AccreditationRecord, AccreditationRecord.body_id == AccreditationBody.id).group_by(
        AccreditationBody.id).all()
    records = AccreditationRecord.active().order_by(AccreditationRecord.id.desc()).limit(20).all()
    return render_template("accreditation/dashboard.html", bodies=bodies, total=total,
                           approved=approved, pending=pending, by_body=by_body, records=records)

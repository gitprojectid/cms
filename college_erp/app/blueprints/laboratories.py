"""Laboratory administration dashboard."""
from flask import Blueprint, render_template
from sqlalchemy import func

from app.core.rbac import login_required, permission_required
from app.extensions import db
from app.models.infrastructure import Laboratory, LaboratoryEquipment

bp = Blueprint("laboratories_ops", __name__, url_prefix="/laboratories")


@bp.route("/dashboard")
@login_required
@permission_required("infrastructure.view")
def dashboard():
    labs = Laboratory.active().all()
    total_equipment = LaboratoryEquipment.active().count()
    faulty = LaboratoryEquipment.active().filter_by(condition="faulty").count()
    by_type = db.session.query(Laboratory.lab_type, func.count(Laboratory.id)).filter(
        Laboratory.is_deleted.is_(False)).group_by(Laboratory.lab_type).all()
    return render_template("laboratories/dashboard.html", labs=labs, total_equipment=total_equipment,
                           faulty=faulty, by_type=by_type)

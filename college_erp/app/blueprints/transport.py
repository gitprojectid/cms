"""Transport management dashboard, allocation and GPS reference."""
from datetime import date

from flask import Blueprint, flash, redirect, render_template, request, url_for

from app.core.audit import log_action
from app.core.rbac import login_required, permission_required
from app.extensions import db
from app.models.transport import (TransportAllocation, TransportRoute,
                                  TransportStop, TransportVehicle, VehicleTrip)

bp = Blueprint("transport_ops", __name__, url_prefix="/transport")


@bp.route("/dashboard")
@login_required
@permission_required("transport.view")
def dashboard():
    vehicles = TransportVehicle.active().all()
    routes = TransportRoute.active().all()
    allocations = TransportAllocation.active().filter_by(status="active").count()
    expiring = [v for v in vehicles if v.insurance_expiry and v.insurance_expiry < date.today()]
    trips = VehicleTrip.query.filter_by(is_deleted=False).order_by(VehicleTrip.id.desc()).limit(10).all()
    return render_template("transport/dashboard.html", vehicles=vehicles, routes=routes,
                           allocations=allocations, expiring=expiring, trips=trips)


@bp.route("/allocate", methods=["POST"])
@login_required
@permission_required("transport.create")
def allocate():
    from app.core.utils import generate_code
    route = db.session.get(TransportRoute, int(request.form["route_id"]))
    if not route:
        flash("Route not found.", "danger")
        return redirect(url_for("transport_ops.dashboard"))
    allocation = TransportAllocation(
        student_id=request.form["student_id"], route_id=route.id,
        stop_id=request.form.get("stop_id") or None,
        pass_number=generate_code(TransportAllocation, "pass_number", "BP", 5),
        valid_from=date.today(), fare_paid=route.fare, status="active")
    db.session.add(allocation)
    log_action("allocate", "TransportAllocation", None, "Transport pass issued", commit=False)
    db.session.commit()
    flash(f"Transport pass {allocation.pass_number} issued.", "success")
    return redirect(url_for("transport_ops.dashboard"))


@bp.route("/gps")
@login_required
@permission_required("transport.view")
def gps():
    """Real-time map is shown when a GPS provider integration is configured."""
    vehicles = TransportVehicle.active().all()
    return render_template("transport/gps.html", vehicles=vehicles)

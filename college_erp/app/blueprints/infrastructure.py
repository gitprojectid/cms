"""Campus infrastructure and facility management dashboard."""
from flask import Blueprint, flash, redirect, render_template, request, url_for
from sqlalchemy import func

from app.core.audit import log_action
from app.core.rbac import current_user, login_required, permission_required
from app.core.utils import generate_maintenance_number
from app.extensions import db
from app.models.infrastructure import MaintenanceTicket, UtilityRecord
from app.models.institution import Building, Room

bp = Blueprint("infrastructure_ops", __name__, url_prefix="/infrastructure")


@bp.route("/dashboard")
@login_required
@permission_required("infrastructure.view")
def dashboard():
    buildings = Building.active().count()
    rooms = Room.active().count()
    available_rooms = Room.active().filter_by(is_available=True).count()
    open_tickets = MaintenanceTicket.query.filter(
        MaintenanceTicket.is_deleted.is_(False),
        MaintenanceTicket.status.notin_(["resolved", "closed"])).count()
    by_status = db.session.query(MaintenanceTicket.status, func.count(MaintenanceTicket.id)).filter(
        MaintenanceTicket.is_deleted.is_(False)).group_by(MaintenanceTicket.status).all()
    utility = UtilityRecord.active().order_by(UtilityRecord.id.desc()).limit(10).all()
    return render_template("infrastructure/dashboard.html", buildings=buildings, rooms=rooms,
                           available_rooms=available_rooms, open_tickets=open_tickets,
                           by_status=by_status, utility=utility)


@bp.route("/complaint", methods=["POST"])
@login_required
@permission_required("infrastructure.create")
def complaint():
    ticket = MaintenanceTicket(
        ticket_number=generate_maintenance_number(),
        title=request.form.get("title", "Facility complaint"),
        category=request.form.get("category", "general"),
        description=request.form.get("description"),
        location=request.form.get("location"),
        priority=request.form.get("priority", "medium"),
        status="new",
        raised_by_id=current_user().id,
    )
    db.session.add(ticket)
    log_action("create", "MaintenanceTicket", None, "Complaint raised", commit=False)
    db.session.commit()
    flash(f"Complaint registered as {ticket.ticket_number}.", "success")
    return redirect(url_for("infrastructure_ops.dashboard"))

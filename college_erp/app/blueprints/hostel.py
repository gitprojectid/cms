"""Hostel administration dashboard and allocation workflow."""
from datetime import date

from flask import Blueprint, flash, redirect, render_template, request, url_for
from sqlalchemy import func

from app.core.audit import log_action
from app.core.rbac import login_required, permission_required
from app.extensions import db
from app.models.hostel import (HostelAllocation, HostelBlock, HostelLeave,
                               HostelRoom)

bp = Blueprint("hostel_ops", __name__, url_prefix="/hostel")


@bp.route("/dashboard")
@login_required
@permission_required("hostel.view")
def dashboard():
    blocks = HostelBlock.active().all()
    total_beds = db.session.query(func.coalesce(func.sum(HostelRoom.capacity), 0)).scalar() or 0
    occupied = db.session.query(func.coalesce(func.sum(HostelRoom.occupied_beds), 0)).scalar() or 0
    occupancy = round(occupied / total_beds * 100, 2) if total_beds else 0
    pending_leave = HostelLeave.query.filter_by(is_deleted=False, status="pending").count()
    allocations = HostelAllocation.query.filter_by(is_deleted=False, status="active").count()
    return render_template("hostel/dashboard.html", blocks=blocks, total_beds=total_beds,
                           occupied=occupied, occupancy=occupancy, pending_leave=pending_leave,
                           allocations=allocations)


@bp.route("/allocate", methods=["POST"])
@login_required
@permission_required("hostel.create")
def allocate():
    room = db.session.get(HostelRoom, int(request.form["room_id"]))
    if not room or (room.occupied_beds or 0) >= (room.capacity or 0):
        flash("Room is full or unavailable.", "danger")
        return redirect(url_for("hostel_ops.dashboard"))
    allocation = HostelAllocation(student_id=request.form["student_id"], room_id=room.id,
                                  bed_number=request.form.get("bed_number"),
                                  check_in_date=date.today(), status="active")
    room.occupied_beds = (room.occupied_beds or 0) + 1
    if room.block:
        room.block.occupied = (room.block.occupied or 0) + 1
    db.session.add(allocation)
    log_action("allocate", "HostelAllocation", None, "Hostel room allocated", commit=False)
    db.session.commit()
    flash("Hostel room allocated.", "success")
    return redirect(url_for("hostel_ops.dashboard"))

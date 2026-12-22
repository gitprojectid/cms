"""Campus security and access control dashboard."""
from datetime import datetime

from flask import Blueprint, flash, redirect, render_template, request, url_for

from app.core.audit import log_action
from app.core.rbac import current_user, login_required, permission_required
from app.extensions import db
from app.models.security import (AccessCard, GateEntry, SecurityIncident,
                                 Visitor)

bp = Blueprint("security_ops", __name__, url_prefix="/security")


@bp.route("/dashboard")
@login_required
@permission_required("security.view")
def dashboard():
    visitors_in = Visitor.query.filter_by(is_deleted=False, status="in").count()
    cards = AccessCard.active().filter_by(is_active=True).count()
    lost = AccessCard.active().filter_by(is_lost=True).count()
    open_incidents = SecurityIncident.query.filter(
        SecurityIncident.is_deleted.is_(False),
        SecurityIncident.status.in_(["open", "investigating"])).count()
    recent_gate = GateEntry.query.filter_by(is_deleted=False).order_by(GateEntry.id.desc()).limit(10).all()
    return render_template("security/dashboard.html", visitors_in=visitors_in, cards=cards,
                           lost=lost, open_incidents=open_incidents, recent_gate=recent_gate)


@bp.route("/visitor/checkin", methods=["POST"])
@login_required
@permission_required("security.create")
def visitor_checkin():
    from app.core.utils import generate_code
    visitor = Visitor(name=request.form["name"], phone=request.form.get("phone"),
                      id_proof_type=request.form.get("id_proof_type"),
                      id_proof_number=request.form.get("id_proof_number"),
                      purpose=request.form.get("purpose"),
                      pass_number=generate_code(Visitor, "pass_number", "VP", 5),
                      in_time=datetime.utcnow(), status="in")
    db.session.add(visitor)
    log_action("checkin", "Visitor", None, f"Visitor {visitor.name} checked in", commit=False)
    db.session.commit()
    flash(f"Visitor pass {visitor.pass_number} issued.", "success")
    return redirect(url_for("security_ops.dashboard"))


@bp.route("/visitor/<int:visitor_id>/checkout", methods=["POST"])
@login_required
@permission_required("security.edit")
def visitor_checkout(visitor_id):
    visitor = db.session.get(Visitor, visitor_id)
    if visitor:
        visitor.out_time = datetime.utcnow()
        visitor.status = "out"
        db.session.commit()
        flash("Visitor checked out.", "success")
    return redirect(url_for("security_ops.dashboard"))

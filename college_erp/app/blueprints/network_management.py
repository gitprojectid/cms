"""Network, Wi-Fi Policy, DNS, RADIUS, and Daemon Service Management."""
from __future__ import annotations

from datetime import datetime

from flask import Blueprint, flash, jsonify, redirect, render_template, request, url_for
from sqlalchemy import func

from app.core.audit import log_action
from app.core.cache import system_cache
from app.core.events import emit
from app.core.rbac import current_user, login_required, permission_required
from app.extensions import db
from app.models.campus_apps import DnsQueryLog, RadiusSession, WebFilterRule
from app.models.network import (
    AccessPoint, BandwidthPolicy, ConfigurationBackup, NetworkAlert,
    NetworkDevice, NetworkLink, VLAN, WirelessSSID,
)
from app.services.service_manager import get_service_manager

bp = Blueprint("network_management", __name__, url_prefix="/network")


@bp.route("/dashboard")
@login_required
@permission_required("network.view")
def dashboard():
    total = NetworkDevice.active().count()
    online = NetworkDevice.active().filter_by(status="online").count()
    offline = NetworkDevice.active().filter_by(status="offline").count()
    aps = AccessPoint.active().count()
    ssids = WirelessSSID.active().count()
    alerts = NetworkAlert.query.filter_by(is_deleted=False, is_resolved=False).order_by(
        NetworkAlert.id.desc()).limit(20).all()
    by_type = db.session.query(NetworkDevice.device_type, func.count(NetworkDevice.id)).filter(
        NetworkDevice.is_deleted.is_(False)).group_by(NetworkDevice.device_type).all()

    svc_mgr = get_service_manager()
    service_status = svc_mgr.get_status()

    dns_total = DnsQueryLog.query.count()
    dns_blocked = DnsQueryLog.query.filter_by(verdict="BLOCKED").count()
    active_wifi_users = RadiusSession.query.filter_by(status="active").count()

    return render_template(
        "network/dashboard.html",
        total=total, online=online, offline=offline,
        aps=aps, ssids=ssids, alerts=alerts, by_type=by_type,
        service_status=service_status,
        dns_total=dns_total, dns_blocked=dns_blocked,
        active_wifi_users=active_wifi_users,
    )


@bp.route("/topology")
@login_required
@permission_required("network.view")
def topology():
    devices = NetworkDevice.active().all()
    links = NetworkLink.active().all()
    return render_template("network/topology.html", devices=devices, links=links)


@bp.route("/topology/data")
@login_required
@permission_required("network.view")
def topology_data():
    devices = NetworkDevice.active().all()
    nodes = [{"id": d.id, "label": d.name, "type": d.device_type, "status": d.status,
              "ip": d.management_ip, "vendor": d.vendor} for d in devices]
    edges = [{"source": l.source_device_id, "target": l.target_device_id,
              "medium": l.medium, "status": l.status} for l in NetworkLink.active().all()]
    return jsonify({"nodes": nodes, "edges": edges})


@bp.route("/policies", methods=["GET", "POST"])
@login_required
@permission_required("network.view")
def policies():
    """Wi-Fi Access Policy: website blocking, bandwidth limits, access hours."""
    if request.method == "POST":
        action = request.form.get("action")
        if action == "add_rule":
            name = request.form.get("name", "New Filter Rule")
            pattern = request.form.get("domain_pattern", "").strip()
            cat = request.form.get("category", "custom")
            act = request.form.get("rule_action", "block")
            applies = request.form.get("applies_to", "students")
            from_t = request.form.get("active_from_time", "00:00")
            to_t = request.form.get("active_to_time", "23:59")
            desc = request.form.get("description", "")

            if pattern:
                rule = WebFilterRule(
                    name=name,
                    domain_pattern=pattern,
                    category=cat,
                    action=act,
                    applies_to=applies,
                    active_from_time=from_t,
                    active_to_time=to_t,
                    description=desc,
                    is_active=True,
                )
                db.session.add(rule)
                db.session.commit()
                system_cache.invalidate_tag("dns_rules")
                flash(f"Rule for '{pattern}' created successfully.", "success")

        elif action == "toggle_rule":
            rule_id = int(request.form.get("rule_id", 0))
            rule = db.session.get(WebFilterRule, rule_id)
            if rule:
                rule.is_active = not rule.is_active
                db.session.commit()
                system_cache.invalidate_tag("dns_rules")
                flash(f"Rule '{rule.name}' {'activated' if rule.is_active else 'deactivated'}.", "info")

        elif action == "delete_rule":
            rule_id = int(request.form.get("rule_id", 0))
            rule = db.session.get(WebFilterRule, rule_id)
            if rule:
                db.session.delete(rule)
                db.session.commit()
                system_cache.invalidate_tag("dns_rules")
                flash("Rule removed.", "warning")

        elif action == "save_bandwidth_tier":
            tier_name = request.form.get("name")
            down = int(request.form.get("download_kbps", 10240))
            up = int(request.form.get("upload_kbps", 5120))
            dev_limit = int(request.form.get("device_limit", 2))
            sched = request.form.get("access_schedule", "06:00-22:00")

            policy = BandwidthPolicy(
                name=tier_name,
                download_kbps=down,
                upload_kbps=up,
                device_limit=dev_limit,
                access_schedule=sched,
            )
            db.session.add(policy)
            db.session.commit()
            flash(f"Bandwidth profile '{tier_name}' saved.", "success")

        return redirect(url_for("network_management.policies"))

    rules = WebFilterRule.query.filter_by(is_deleted=False).order_by(WebFilterRule.id.desc()).all()
    bw_policies = BandwidthPolicy.query.filter_by(is_deleted=False).all()
    return render_template("network/policies.html", rules=rules, bw_policies=bw_policies)


@bp.route("/dns-logs")
@login_required
@permission_required("network.view")
def dns_logs():
    """Live DNS Query Log viewer for network security monitoring."""
    verdict = request.args.get("verdict")
    q = request.args.get("q", "").strip()

    query = DnsQueryLog.query.order_by(DnsQueryLog.id.desc())
    if verdict:
        query = query.filter_by(verdict=verdict)
    if q:
        query = query.filter(DnsQueryLog.domain.ilike(f"%{q}%"))

    logs = query.limit(100).all()
    total_count = DnsQueryLog.query.count()
    blocked_count = DnsQueryLog.query.filter_by(verdict="BLOCKED").count()

    return render_template(
        "network/dns_logs.html",
        logs=logs,
        total_count=total_count,
        blocked_count=blocked_count,
        verdict=verdict,
        q=q,
    )


@bp.route("/radius-sessions")
@login_required
@permission_required("network.view")
def radius_sessions():
    """Active and past RADIUS 802.1X Wi-Fi sessions."""
    sessions = RadiusSession.query.order_by(RadiusSession.id.desc()).limit(100).all()
    active_count = RadiusSession.query.filter_by(status="active").count()
    total_data_bytes = (
        db.session.query(func.coalesce(func.sum(RadiusSession.bytes_in + RadiusSession.bytes_out), 0))
        .scalar()
    ) or 0
    total_data_gb = round(total_data_bytes / (1024 * 1024 * 1024), 2)

    return render_template(
        "network/radius_sessions.html",
        sessions=sessions,
        active_count=active_count,
        total_data_gb=total_data_gb,
    )


@bp.route("/radius-sessions/<int:session_id>/disconnect", methods=["POST"])
@login_required
@permission_required("network.view")
def disconnect_session(session_id):
    """Force disconnect a connected client from campus Wi-Fi."""
    sess = db.session.get(RadiusSession, session_id)
    if sess:
        sess.status = "disconnected"
        sess.stopped_at = datetime.utcnow()
        sess.terminate_cause = "Admin-Reset"
        db.session.commit()
        flash(f"User {sess.username} ({sess.mac_address}) disconnected.", "warning")
    return redirect(url_for("network_management.radius_sessions"))


@bp.route("/services/control", methods=["POST"])
@login_required
@permission_required("network.view")
def service_control():
    """Start, stop, or restart campus background network daemons."""
    svc = request.form.get("service")
    action = request.form.get("action")
    mgr = get_service_manager()

    if action == "restart_all":
        mgr.stop_all()
        mgr.start_all()
        flash("All background campus services (DNS, RADIUS, LDAP, SMTP) restarted.", "success")
    elif action == "start":
        if svc == "dns":
            mgr.dns.start()
        elif svc == "radius":
            mgr.radius.start()
        elif svc == "ldap":
            mgr.ldap.start()
        elif svc == "smtp":
            mgr.smtp.start()
        flash(f"Service {svc.upper()} started.", "info")
    elif action == "stop":
        if svc == "dns":
            mgr.dns.stop()
        elif svc == "radius":
            mgr.radius.stop()
        elif svc == "ldap":
            mgr.ldap.stop()
        elif svc == "smtp":
            mgr.smtp.stop()
        flash(f"Service {svc.upper()} stopped.", "warning")

    return redirect(url_for("network_management.dashboard"))


@bp.route("/telemetry")
@login_required
@permission_required("network.view")
def telemetry():
    """Live JSON telemetry feed for real-time dashboard graphs and monitoring."""
    mgr = get_service_manager()
    dns_metrics = mgr.dns.get_metrics() if hasattr(mgr.dns, "get_metrics") else {}

    active_sessions = RadiusSession.query.filter_by(status="active").count()
    total_dns_queries = DnsQueryLog.query.count()
    total_blocked = DnsQueryLog.query.filter_by(verdict="BLOCKED").count()

    return jsonify({
        "status": "ok",
        "timestamp": datetime.utcnow().isoformat(),
        "dns": dns_metrics,
        "wifi": {
            "active_sessions": active_sessions,
            "total_dns_queries": total_dns_queries,
            "total_dns_blocked": total_blocked,
            "block_rate": round((total_blocked / max(1, total_dns_queries)) * 100, 1),
        },
        "services": mgr.get_status(),
    })

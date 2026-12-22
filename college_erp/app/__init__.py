"""Application factory for the College ERP."""
from __future__ import annotations

import os
from datetime import datetime

from flask import Flask, g, render_template, request
from werkzeug.exceptions import HTTPException

from app.config import Config, ProductionConfig, TestingConfig
from app.core.async_logger import async_logger
from app.core.rbac import current_user, load_current_user
from app.core.security import generate_csrf_token, validate_csrf
from app.extensions import db

CONFIG_MAP = {
    "development": Config,
    "testing": TestingConfig,
    "production": ProductionConfig,
}


def create_app(config_name: str | None = None) -> Flask:
    config_name = config_name or os.getenv("FLASK_ENV", "development")
    app = Flask(__name__, instance_relative_config=False)
    app.config.from_object(CONFIG_MAP.get(config_name, Config))

    _ensure_directories(app)
    db.init_app(app)
    async_logger.init_app(app)

    _register_models()
    _register_blueprints(app)
    _register_hooks(app)
    _register_context(app)
    _register_error_handlers(app)

    @app.route("/")
    def index():
        from flask import redirect, url_for
        return redirect(url_for("dashboard.index"))

    return app


def _ensure_directories(app: Flask):
    for key in ("UPLOAD_FOLDER", "DOCUMENT_FOLDER", "REPORT_FOLDER", "BACKUP_FOLDER", "LOG_FOLDER"):
        path = app.config.get(key)
        if path:
            os.makedirs(path, exist_ok=True)


def _register_models():
    # Importing the package registers all mappers with SQLAlchemy.
    import app.models  # noqa: F401


def _register_blueprints(app: Flask):
    # --- generic CRUD blueprints generated from the resource registry -------
    from app.core.crud import build_crud_blueprint
    from app.core.registry import RESOURCES

    for cfg in RESOURCES:
        app.register_blueprint(build_crud_blueprint(cfg))

    # --- hand-written workflow blueprints ----------------------------------
    from app.blueprints.auth import bp as auth_bp
    from app.blueprints.dashboard import bp as dashboard_bp
    from app.blueprints.administration import bp as administration_bp
    from app.blueprints.admissions import bp as admissions_bp
    from app.blueprints.students import bp as students_bp
    from app.blueprints.attendance import bp as attendance_bp
    from app.blueprints.timetable import bp as timetable_bp
    from app.blueprints.examinations import bp as examinations_bp
    from app.blueprints.fees import bp as fees_bp
    from app.blueprints.faculty import bp as faculty_bp
    from app.blueprints.laboratories import bp as laboratories_bp
    from app.blueprints.infrastructure import bp as infrastructure_bp
    from app.blueprints.network_management import bp as network_bp
    from app.blueprints.digital_identity import bp as digital_identity_bp
    from app.blueprints.library import bp as library_bp
    from app.blueprints.hostel import bp as hostel_bp
    from app.blueprints.transport import bp as transport_bp
    from app.blueprints.inventory import bp as inventory_bp
    from app.blueprints.placement import bp as placement_bp
    from app.blueprints.research import bp as research_bp
    from app.blueprints.accreditation import bp as accreditation_bp
    from app.blueprints.lms import bp as lms_bp
    from app.blueprints.security import bp as security_bp
    from app.blueprints.helpdesk import bp as helpdesk_bp
    from app.blueprints.notifications import bp as notifications_bp
    from app.blueprints.ai_assistant import bp as ai_bp
    from app.blueprints.reports import bp as reports_bp
    from app.blueprints.portal import bp as portal_bp
    from app.blueprints.api import bp as api_bp
    from app.blueprints.cloud import bp as cloud_bp
    from app.blueprints.mail import bp as mail_bp

    for bp in (
        auth_bp, dashboard_bp, administration_bp, admissions_bp, students_bp,
        attendance_bp, timetable_bp, examinations_bp, fees_bp, faculty_bp,
        laboratories_bp, infrastructure_bp, network_bp, digital_identity_bp,
        library_bp, hostel_bp, transport_bp, inventory_bp, placement_bp,
        research_bp, accreditation_bp, lms_bp, security_bp, helpdesk_bp,
        notifications_bp, ai_bp, reports_bp, portal_bp, api_bp,
        cloud_bp, mail_bp,
    ):
        app.register_blueprint(bp)


def _register_hooks(app: Flask):
    app.before_request(load_current_user(__import__("app.models", fromlist=["User"]).User))

    @app.before_request
    def _csrf_and_access():
        validate_csrf()

    @app.after_request
    def _log_access(response):
        try:
            if request.endpoint and not request.path.startswith("/static"):
                user_id = g.user.id if getattr(g, "user", None) else None
                async_logger.log_access(
                    user_id=user_id,
                    path=request.path,
                    method=request.method,
                    status_code=response.status_code,
                    ip_address=request.remote_addr,
                )
        except Exception:  # noqa: BLE001 - logging must never break a request
            pass
        return response


def _register_context(app: Flask):
    @app.context_processor
    def inject_globals():
        from app.core.registry import RESOURCES

        user = current_user()
        nav = _build_nav(user, RESOURCES)
        unread = 0
        if user:
            from app.models.notifications import Notification
            unread = Notification.query.filter_by(recipient_user_id=user.id, is_read=False).count()
        return {
            "current_user": user,
            "csrf_token": generate_csrf_token,
            "nav_groups": nav,
            "unread_notifications": unread,
            "app_name": "College ERP",
            "institution_name": app.config.get("DEFAULT_INSTITUTION_NAME"),
            "current_year": datetime.utcnow().year,
        }

    @app.template_filter("dt")
    def _dt(value, fmt="%d %b %Y"):
        if not value:
            return "-"
        if isinstance(value, str):
            return value
        return value.strftime(fmt)

    @app.template_filter("money")
    def _money(value):
        try:
            return f"{float(value):,.2f}"
        except (TypeError, ValueError):
            return value


def _build_nav(user, resources):
    """Build the sidebar navigation respecting the current user's permissions."""
    custom = [
        {"group": "Overview", "items": [
            {"label": "Dashboard", "endpoint": "dashboard.index", "icon": "bi-speedometer2"},
            {"label": "AI Assistant", "endpoint": "ai_assistant.chat", "icon": "bi-robot"},
            {"label": "AI Control Panel", "endpoint": "ai_assistant.control_panel", "icon": "bi-cpu"},
            {"label": "Campus Cloud", "endpoint": "cloud.index", "icon": "bi-cloud-arrow-up"},
            {"label": "College Webmail", "endpoint": "mail.inbox", "icon": "bi-envelope-at"},
            {"label": "Reports", "endpoint": "reports.index", "icon": "bi-graph-up", "perm": "reports.view"},
            {"label": "My Portal", "endpoint": "portal.home", "icon": "bi-person-circle"},
        ]},
        {"group": "Workflows", "items": [
            {"label": "Admissions", "endpoint": "admissions.index", "icon": "bi-person-plus", "perm": "admissions.view"},
            {"label": "Attendance entry", "endpoint": "attendance_ops.entry", "icon": "bi-calendar-check", "perm": "attendance.create"},
            {"label": "Timetable builder", "endpoint": "timetable_ops.builder", "icon": "bi-table", "perm": "timetable.view"},
            {"label": "Hall tickets", "endpoint": "examinations_ops.hall_tickets", "icon": "bi-ticket-perforated", "perm": "examinations.view"},
            {"label": "AI Exam Evaluator", "endpoint": "examinations_ops.ai_evaluator", "icon": "bi-file-earmark-check", "perm": "examinations.view"},
            {"label": "Marks entry", "endpoint": "examinations_ops.marks_entry", "icon": "bi-123", "perm": "results.create"},
            {"label": "Fee counter", "endpoint": "fees_ops.counter", "icon": "bi-cash-coin", "perm": "fees.create"},
            {"label": "Helpdesk & AI Triage", "endpoint": "helpdesk_ops.dashboard", "icon": "bi-life-preserver", "perm": "helpdesk.view"},
            {"label": "Wi-Fi Policies & DNS", "endpoint": "network_management.policies", "icon": "bi-shield-check", "perm": "network.view"},
            {"label": "RADIUS Sessions", "endpoint": "network_management.radius_sessions", "icon": "bi-wifi", "perm": "network.view"},
            {"label": "DNS Query Logs", "endpoint": "network_management.dns_logs", "icon": "bi-journal-code", "perm": "network.view"},
            {"label": "Network topology", "endpoint": "network_management.topology", "icon": "bi-diagram-3", "perm": "network.view"},
            {"label": "API docs", "endpoint": "api.docs", "icon": "bi-braces", "perm": "reports.view"},
            {"label": "System administration", "endpoint": "administration.index", "icon": "bi-gear", "perm": "administration.view"},
        ]},
    ]

    groups: dict[str, list] = {}
    for entry in custom:
        groups.setdefault(entry["group"], [])
        for item in entry["items"]:
            if _allowed(user, item.get("perm")):
                groups[entry["group"]].append(item)

    for cfg in resources:
        if not _allowed(user, f"{cfg.permission_module}.view"):
            continue
        groups.setdefault(cfg.group, [])
        groups[cfg.group].append({
            "label": cfg.title, "endpoint": f"{cfg.name}.index", "icon": cfg.icon,
        })

    order = ["Overview", "Workflows", "Academics", "Students", "Faculty", "HR",
             "Attendance", "Timetable", "Examinations", "Results", "Fees", "Finance",
             "Infrastructure", "Inventory", "Network", "Digital identity", "Library",
             "Hostel", "Transport", "Placement", "Research", "Accreditation", "LMS",
             "Security", "Helpdesk", "Notifications", "Automation", "Administration",
             "General"]
    return [{"group": name, "items": groups[name]} for name in order if name in groups]


def _allowed(user, perm):
    if not perm:
        return True
    if user is None:
        return False
    return user.has_permission(perm)


def _register_error_handlers(app: Flask):
    @app.errorhandler(403)
    def _forbidden(err):
        return render_template("errors/error.html", code=403,
                               message=getattr(err, "description", "Forbidden")), 403

    @app.errorhandler(404)
    def _not_found(err):
        return render_template("errors/error.html", code=404,
                               message="The page or record you requested was not found."), 404

    @app.errorhandler(400)
    def _bad_request(err):
        return render_template("errors/error.html", code=400,
                               message=getattr(err, "description", "Bad request")), 400

    @app.errorhandler(500)
    def _server_error(err):
        db.session.rollback()
        return render_template("errors/error.html", code=500,
                               message="An unexpected server error occurred."), 500

    @app.errorhandler(Exception)
    def _unhandled(err):
        if isinstance(err, HTTPException):
            return err
        app.logger.exception("Unhandled error: %s", err)
        db.session.rollback()
        return render_template("errors/error.html", code=500,
                               message="An unexpected server error occurred."), 500

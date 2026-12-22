"""System administration panel: users, roles, health, backups, logs, integrations."""
import os
import shutil
from datetime import datetime

from flask import (Blueprint, current_app, flash, redirect, render_template,
                   request, send_file, url_for)

from app.core.audit import log_action
from app.core.rbac import current_user, login_required, permission_required, role_required
from app.core.security import validate_password_policy
from app.core.utils import paginate
from app.extensions import db
from app.models.identity import AccessLog, AuditLog, Permission, Role, User

bp = Blueprint("administration", __name__, url_prefix="/administration")


@bp.route("/")
@login_required
@permission_required("administration.view")
def index():
    from app.models.academics import Employee
    from app.models.students import Student

    db_uri = current_app.config["SQLALCHEMY_DATABASE_URI"]
    db_size = None
    if db_uri.startswith("sqlite"):
        path = db_uri.replace("sqlite:///", "")
        if os.path.exists(path):
            db_size = round(os.path.getsize(path) / 1024 / 1024, 2)

    health = {
        "database": "Connected",
        "db_engine": "SQLite" if db_uri.startswith("sqlite") else "PostgreSQL",
        "db_size_mb": db_size,
        "users": User.active().count(),
        "students": Student.active().count(),
        "employees": Employee.active().count(),
        "roles": Role.active().count(),
        "permissions": Permission.active().count(),
        "maintenance_mode": current_app.config.get("MAINTENANCE_MODE", False),
        "email_service": current_app.config.get("MAIL_SERVER"),
        "sms_provider": current_app.config.get("SMS_PROVIDER"),
        "payment_gateway": current_app.config.get("PAYMENT_GATEWAY"),
        "ai_provider": current_app.config.get("AI_PROVIDER"),
    }
    backups = []
    backup_dir = current_app.config["BACKUP_FOLDER"]
    if os.path.isdir(backup_dir):
        backups = sorted(os.listdir(backup_dir), reverse=True)[:10]
    recent_audit = AuditLog.query.order_by(AuditLog.id.desc()).limit(15).all()
    return render_template("administration/index.html", health=health, backups=backups,
                           recent_audit=recent_audit)


@bp.route("/users")
@login_required
@permission_required("administration.view")
def users():
    query = User.query.filter_by(is_deleted=False)
    q = request.args.get("q", "").strip()
    if q:
        query = query.filter(db.or_(User.username.ilike(f"%{q}%"), User.full_name.ilike(f"%{q}%"),
                                    User.email.ilike(f"%{q}%")))
    page = paginate(query.order_by(User.id.desc()), request.args.get("page", 1))
    return render_template("administration/users.html", page=page, q=q)


@bp.route("/users/create", methods=["GET", "POST"])
@login_required
@permission_required("administration.create")
def user_create():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")
        role_ids = request.form.getlist("role_ids")
        if User.query.filter_by(username=username).first():
            flash("Username already exists.", "danger")
        elif User.query.filter_by(email=email).first():
            flash("Email already exists.", "danger")
        else:
            errors = validate_password_policy(password)
            if errors:
                for e in errors:
                    flash(e, "danger")
            else:
                user = User(username=username, email=email,
                            full_name=request.form.get("full_name", username),
                            phone=request.form.get("phone"), is_active=True,
                            created_by_id=current_user().id)
                user.set_password(password)
                if role_ids:
                    user.roles = Role.query.filter(Role.id.in_(role_ids)).all()
                db.session.add(user)
                db.session.flush()
                log_action("create", "User", user.id, f"Created user {username}", commit=False)
                db.session.commit()
                flash("User created successfully.", "success")
                return redirect(url_for("administration.users"))
    return render_template("administration/user_form.html", user=None,
                           roles=Role.active().all())


@bp.route("/users/<int:user_id>/edit", methods=["GET", "POST"])
@login_required
@permission_required("administration.edit")
def user_edit(user_id):
    user = db.session.get(User, user_id)
    if not user:
        from flask import abort
        abort(404)
    if request.method == "POST":
        user.full_name = request.form.get("full_name", user.full_name)
        user.email = request.form.get("email", user.email)
        user.phone = request.form.get("phone")
        user.is_active = request.form.get("is_active") == "on"
        user.mfa_enabled = request.form.get("mfa_enabled") == "on"
        role_ids = request.form.getlist("role_ids")
        user.roles = Role.query.filter(Role.id.in_(role_ids)).all() if role_ids else []
        new_password = request.form.get("password")
        if new_password:
            errors = validate_password_policy(new_password)
            if errors:
                for e in errors:
                    flash(e, "danger")
                return render_template("administration/user_form.html", user=user, roles=Role.active().all())
            user.set_password(new_password)
        log_action("update", "User", user.id, "Updated user", commit=False)
        db.session.commit()
        flash("User updated.", "success")
        return redirect(url_for("administration.users"))
    return render_template("administration/user_form.html", user=user, roles=Role.active().all())


@bp.route("/roles/<int:role_id>/permissions", methods=["GET", "POST"])
@login_required
@permission_required("administration.edit")
def role_permissions(role_id):
    role = db.session.get(Role, role_id)
    if not role:
        from flask import abort
        abort(404)
    if request.method == "POST":
        perm_ids = request.form.getlist("permission_ids")
        role.permissions = Permission.query.filter(Permission.id.in_(perm_ids)).all() if perm_ids else []
        log_action("update", "Role", role.id, f"Updated permissions for {role.code}", commit=False)
        db.session.commit()
        flash("Permissions updated.", "success")
        return redirect(url_for("administration.role_permissions", role_id=role.id))
    permissions = Permission.active().order_by(Permission.module, Permission.code).all()
    grouped: dict[str, list] = {}
    for p in permissions:
        grouped.setdefault(p.module, []).append(p)
    assigned = {p.id for p in role.permissions}
    return render_template("administration/role_permissions.html", role=role,
                           grouped=grouped, assigned=assigned)


@bp.route("/backups", methods=["GET", "POST"])
@login_required
@permission_required("administration.view")
def backups():
    backup_dir = current_app.config["BACKUP_FOLDER"]
    if request.method == "POST":
        db_uri = current_app.config["SQLALCHEMY_DATABASE_URI"]
        if db_uri.startswith("sqlite"):
            src = db_uri.replace("sqlite:///", "")
            if os.path.exists(src):
                stamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
                dst = os.path.join(backup_dir, f"college_erp_{stamp}.db")
                shutil.copy2(src, dst)
                log_action("backup", "Database", None, f"Backup created: {dst}")
                flash(f"Backup created: {os.path.basename(dst)}", "success")
            else:
                flash("Database file not found.", "danger")
        else:
            flash("Automated backups are configured at the database server for PostgreSQL deployments.", "info")
        return redirect(url_for("administration.backups"))
    files = sorted(os.listdir(backup_dir), reverse=True) if os.path.isdir(backup_dir) else []
    return render_template("administration/backups.html", files=files)


@bp.route("/logs")
@login_required
@permission_required("administration.view")
def logs():
    audit_page = paginate(AuditLog.query.order_by(AuditLog.id.desc()), request.args.get("page", 1), 30)
    access_page = paginate(AccessLog.query.order_by(AccessLog.id.desc()),
                           request.args.get("access_page", 1), 30)
    return render_template("administration/logs.html", audit_page=audit_page, access_page=access_page)


@bp.route("/integrations")
@login_required
@permission_required("administration.view")
def integrations():
    items = [
        {"name": "Email / SMTP", "status": "configured" if current_app.config.get("MAIL_USERNAME") else "not_configured",
         "detail": current_app.config.get("MAIL_SERVER")},
        {"name": "SMS gateway", "status": current_app.config.get("SMS_PROVIDER"),
         "detail": f"Sender: {current_app.config.get('SMS_SENDER_ID')}"},
        {"name": "Payment gateway", "status": current_app.config.get("PAYMENT_GATEWAY"),
         "detail": "Keys configured" if current_app.config.get("PAYMENT_KEY_ID") else "Keys missing"},
        {"name": "AI / LLM", "status": current_app.config.get("AI_PROVIDER"),
         "detail": current_app.config.get("OLLAMA_BASE_URL")},
        {"name": "LDAP / Active Directory", "status": "configurable", "detail": "Manage in Identity providers"},
        {"name": "RADIUS / Wi-Fi auth", "status": "configurable", "detail": "Manage in Network module"},
    ]
    return render_template("administration/integrations.html", items=items)

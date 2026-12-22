"""Authentication: login, logout, password management."""
from datetime import datetime, timedelta

from flask import (Blueprint, current_app, flash, redirect, render_template,
                   request, session, url_for)

from app.core.audit import log_action
from app.core.rbac import current_user, login_required, login_user, logout_user
from app.core.security import validate_password_policy
from app.extensions import db
from app.models.identity import LoginSession, User
from app.models.base import utcnow

bp = Blueprint("auth", __name__, url_prefix="/auth")


@bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user():
        return redirect(url_for("dashboard.index"))

    if request.method == "POST":
        identifier = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        remember = request.form.get("remember") == "on"

        user = User.query.filter(
            (User.username == identifier) | (User.email == identifier)
        ).filter_by(is_deleted=False).first()

        session_log = LoginSession(ip_address=request.remote_addr,
                                   user_agent=request.user_agent.string[:255] if request.user_agent else None)

        if user and user.is_locked:
            session_log.was_successful = False
            session_log.failure_reason = "account_locked"
            db.session.add(session_log)
            db.session.commit()
            flash("Account is temporarily locked. Try again later.", "danger")
            return render_template("auth/login.html")

        if not user or not user.check_password(password) or not user.is_active:
            if user:
                user.failed_login_count = (user.failed_login_count or 0) + 1
                if user.failed_login_count >= current_app.config.get("LOGIN_MAX_ATTEMPTS", 5):
                    user.locked_until = utcnow() + timedelta(
                        minutes=current_app.config.get("LOGIN_LOCKOUT_MINUTES", 15))
                    user.failed_login_count = 0
            session_log.user_id = user.id if user else None
            session_log.was_successful = False
            session_log.failure_reason = "invalid_credentials"
            db.session.add(session_log)
            db.session.commit()
            flash("Invalid username or password.", "danger")
            return render_template("auth/login.html")

        # success
        user.failed_login_count = 0
        user.locked_until = None
        user.last_login_at = utcnow()
        user.last_login_ip = request.remote_addr
        session_log.user_id = user.id
        session_log.was_successful = True
        db.session.add(session_log)
        log_action("login", "User", user.id, f"{user.username} logged in", user_id=user.id, commit=False)
        db.session.commit()

        login_user(user, remember=remember)
        if user.must_change_password:
            flash("Please change your temporary password.", "warning")
            return redirect(url_for("auth.change_password"))
        nxt = request.args.get("next")
        if nxt and nxt.startswith("/"):
            return redirect(nxt)
        return redirect(url_for("dashboard.index"))

    return render_template("auth/login.html")


@bp.route("/logout")
@login_required
def logout():
    user = current_user()
    log_action("logout", "User", user.id, f"{user.username} logged out")
    logout_user()
    flash("You have been signed out.", "info")
    return redirect(url_for("auth.login"))


@bp.route("/change-password", methods=["GET", "POST"])
@login_required
def change_password():
    user = current_user()
    if request.method == "POST":
        current = request.form.get("current_password", "")
        new = request.form.get("new_password", "")
        confirm = request.form.get("confirm_password", "")
        if not user.check_password(current):
            flash("Current password is incorrect.", "danger")
        elif new != confirm:
            flash("New passwords do not match.", "danger")
        else:
            errors = validate_password_policy(new)
            if errors:
                for err in errors:
                    flash(err, "danger")
            else:
                user.set_password(new)
                log_action("change_password", "User", user.id, "Password changed", commit=False)
                db.session.commit()
                flash("Password updated successfully.", "success")
                return redirect(url_for("dashboard.index"))
    return render_template("auth/change_password.html")


@bp.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    user = current_user()
    if request.method == "POST":
        user.full_name = request.form.get("full_name", user.full_name)
        user.email = request.form.get("email", user.email)
        user.phone = request.form.get("phone", user.phone)
        user.preferred_theme = request.form.get("preferred_theme", user.preferred_theme)
        log_action("update", "User", user.id, "Profile updated", commit=False)
        db.session.commit()
        flash("Profile updated.", "success")
        return redirect(url_for("auth.profile"))
    return render_template("auth/profile.html")

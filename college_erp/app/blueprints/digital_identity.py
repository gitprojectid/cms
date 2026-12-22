"""Digital identity and email provisioning dashboard."""
from flask import Blueprint, flash, redirect, render_template, request, url_for

from app.core.audit import log_action
from app.core.rbac import current_user, login_required, permission_required
from app.core.services import provision_email
from app.extensions import db
from app.models.identity import User
from app.models.it_identity import (EmailAccount, IdentityProvider,
                                    InstitutionalAccount, SoftwareLicense)

bp = Blueprint("digital_identity_ops", __name__, url_prefix="/digital-identity")


@bp.route("/dashboard")
@login_required
@permission_required("digital_identity.view")
def dashboard():
    emails = EmailAccount.active().count()
    active = EmailAccount.active().filter_by(is_active=True).count()
    suspended = emails - active
    providers = IdentityProvider.active().all()
    licenses = SoftwareLicense.active().all()
    accounts = InstitutionalAccount.active().count()
    recent = EmailAccount.active().order_by(EmailAccount.id.desc()).limit(10).all()
    return render_template("digital_identity/dashboard.html", emails=emails, active=active,
                           suspended=suspended, providers=providers, licenses=licenses,
                           accounts=accounts, recent=recent)


@bp.route("/provision", methods=["POST"])
@login_required
@permission_required("digital_identity.create")
def provision():
    user = db.session.get(User, int(request.form["user_id"]))
    if not user:
        flash("User not found.", "danger")
        return redirect(url_for("digital_identity_ops.dashboard"))
    if EmailAccount.query.filter_by(user_id=user.id, is_deleted=False).first():
        flash("User already has an email account.", "warning")
        return redirect(url_for("digital_identity_ops.dashboard"))
    account = provision_email(user, request.form.get("account_type", "student"))
    log_action("provision_email", "EmailAccount", account.id, f"Provisioned {account.email_address}")
    db.session.commit()
    flash(f"Email account {account.email_address} provisioned.", "success")
    return redirect(url_for("digital_identity_ops.dashboard"))

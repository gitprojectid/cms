"""Digital identity, email provisioning and directory integration models."""
from app.extensions import db
from app.models.base import BaseModel


class EmailAccount(BaseModel):
    __tablename__ = "email_accounts"

    user_id = db.Column(db.Integer, db.ForeignKey("users.id"))
    email_address = db.Column(db.String(180), unique=True, nullable=False, index=True)
    account_type = db.Column(db.String(30))  # student/faculty/employee/department/official
    provider = db.Column(db.String(40), default="institutional")  # m365/google_workspace/institutional
    mailbox_quota_mb = db.Column(db.Integer, default=5120)
    used_mb = db.Column(db.Numeric(10, 2), default=0)
    is_active = db.Column(db.Boolean, default=True)
    provisioned_on = db.Column(db.Date)
    suspended_on = db.Column(db.Date)
    password_expires_on = db.Column(db.Date)
    must_change_password = db.Column(db.Boolean, default=True)

    user = db.relationship("User", foreign_keys=[user_id])


class InstitutionalAccount(BaseModel):
    __tablename__ = "institutional_accounts"

    user_id = db.Column(db.Integer, db.ForeignKey("users.id"))
    system = db.Column(db.String(60))  # portal/library/lms/wifi/exam/lab
    username = db.Column(db.String(80))
    is_active = db.Column(db.Boolean, default=True)
    provisioned_on = db.Column(db.Date)
    deprovisioned_on = db.Column(db.Date)
    sync_status = db.Column(db.String(30), default="synced")

    user = db.relationship("User", foreign_keys=[user_id])


class IdentityProvider(BaseModel):
    __tablename__ = "identity_providers"

    name = db.Column(db.String(80), nullable=False)
    provider_type = db.Column(db.String(40))  # ldap/active_directory/oauth2/oidc/saml
    host = db.Column(db.String(150))
    port = db.Column(db.Integer)
    base_dn = db.Column(db.String(255))
    client_id = db.Column(db.String(120))
    is_enabled = db.Column(db.Boolean, default=False)
    last_sync = db.Column(db.DateTime)
    connection_status = db.Column(db.String(30), default="not_tested")
    # secrets stored encrypted / in environment, never plaintext in DB or frontend
    secret_ref = db.Column(db.String(120))


class DirectorySyncLog(BaseModel):
    __tablename__ = "directory_sync_logs"

    provider_id = db.Column(db.Integer, db.ForeignKey("identity_providers.id"))
    started_at = db.Column(db.DateTime)
    finished_at = db.Column(db.DateTime)
    created_count = db.Column(db.Integer, default=0)
    updated_count = db.Column(db.Integer, default=0)
    failed_count = db.Column(db.Integer, default=0)
    status = db.Column(db.String(20), default="success")
    message = db.Column(db.Text)

    provider = db.relationship("IdentityProvider")


class SoftwareLicense(BaseModel):
    __tablename__ = "software_licenses"

    name = db.Column(db.String(150), nullable=False)
    vendor = db.Column(db.String(120))
    license_type = db.Column(db.String(40))  # perpetual/subscription/volume
    total_seats = db.Column(db.Integer, default=0)
    used_seats = db.Column(db.Integer, default=0)
    expiry_date = db.Column(db.Date)
    cost = db.Column(db.Numeric(12, 2), default=0)
    license_key_ref = db.Column(db.String(120))


class StudentDeviceRecord(BaseModel):
    __tablename__ = "student_device_records"

    student_id = db.Column(db.Integer, db.ForeignKey("students.id"))
    device_name = db.Column(db.String(120))
    hostname = db.Column(db.String(120))
    ip_address = db.Column(db.String(45))
    mac_address = db.Column(db.String(30))
    operating_system = db.Column(db.String(80))
    installed_apps = db.Column(db.Text)
    ram_gb = db.Column(db.Integer)
    cpu = db.Column(db.String(80))
    storage_gb = db.Column(db.Integer)
    laboratory_id = db.Column(db.Integer, db.ForeignKey("laboratories.id"))
    asset_status = db.Column(db.String(30), default="active")
    last_inventory_scan = db.Column(db.DateTime)

    student = db.relationship("Student")

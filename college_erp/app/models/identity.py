"""Identity, access-control and audit models."""
from datetime import datetime

from werkzeug.security import check_password_hash, generate_password_hash

from app.extensions import db
from app.models.base import BaseModel, TimestampMixin, utcnow

# ---------------------------------------------------------------------------
# Association tables
# ---------------------------------------------------------------------------
user_roles = db.Table(
    "user_roles",
    db.Column("user_id", db.Integer, db.ForeignKey("users.id"), primary_key=True),
    db.Column("role_id", db.Integer, db.ForeignKey("roles.id"), primary_key=True),
)

role_permissions = db.Table(
    "role_permissions",
    db.Column("role_id", db.Integer, db.ForeignKey("roles.id"), primary_key=True),
    db.Column("permission_id", db.Integer, db.ForeignKey("permissions.id"), primary_key=True),
)


class User(BaseModel):
    __tablename__ = "users"

    username = db.Column(db.String(80), unique=True, nullable=False, index=True)
    email = db.Column(db.String(180), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    full_name = db.Column(db.String(180), nullable=False)
    phone = db.Column(db.String(30))
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    is_superuser = db.Column(db.Boolean, default=False, nullable=False)
    mfa_enabled = db.Column(db.Boolean, default=False, nullable=False)
    mfa_secret = db.Column(db.String(64))
    must_change_password = db.Column(db.Boolean, default=False, nullable=False)
    password_changed_at = db.Column(db.DateTime, default=utcnow)
    last_login_at = db.Column(db.DateTime)
    last_login_ip = db.Column(db.String(64))
    failed_login_count = db.Column(db.Integer, default=0, nullable=False)
    locked_until = db.Column(db.DateTime)
    preferred_theme = db.Column(db.String(10), default="light")

    roles = db.relationship("Role", secondary=user_roles, backref="users", lazy="selectin")

    # Linked profiles (one of these may be set depending on the role)
    student = db.relationship("Student", back_populates="user", uselist=False, foreign_keys="Student.user_id")
    employee = db.relationship("Employee", back_populates="user", uselist=False, foreign_keys="Employee.user_id")

    # -- password helpers ------------------------------------------------
    def set_password(self, raw_password: str):
        self.password_hash = generate_password_hash(raw_password)
        self.password_changed_at = utcnow()
        self.must_change_password = False

    def check_password(self, raw_password: str) -> bool:
        return check_password_hash(self.password_hash, raw_password)

    @property
    def is_locked(self) -> bool:
        return bool(self.locked_until and self.locked_until > utcnow())

    # -- RBAC helpers ----------------------------------------------------
    @property
    def role_codes(self) -> set[str]:
        return {role.code for role in self.roles}

    def has_role(self, *codes: str) -> bool:
        if self.is_superuser:
            return True
        return bool(self.role_codes.intersection(set(codes)))

    def permission_codes(self) -> set[str]:
        if self.is_superuser:
            return {"*"}
        codes: set[str] = set()
        for role in self.roles:
            for perm in role.permissions:
                codes.add(perm.code)
        return codes

    def has_permission(self, code: str) -> bool:
        if self.is_superuser:
            return True
        codes = self.permission_codes()
        if "*" in codes or code in codes:
            return True
        # wildcard support e.g. "students.*" grants "students.create"
        module = code.split(".")[0]
        return f"{module}.*" in codes

    def __repr__(self) -> str:
        return f"<User {self.username}>"


class Role(BaseModel):
    __tablename__ = "roles"

    name = db.Column(db.String(80), unique=True, nullable=False)
    code = db.Column(db.String(40), unique=True, nullable=False, index=True)
    description = db.Column(db.String(255))
    is_system = db.Column(db.Boolean, default=False, nullable=False)

    permissions = db.relationship("Permission", secondary=role_permissions, backref="roles", lazy="selectin")

    def __repr__(self) -> str:
        return f"<Role {self.code}>"


class Permission(BaseModel):
    __tablename__ = "permissions"

    code = db.Column(db.String(80), unique=True, nullable=False, index=True)
    name = db.Column(db.String(120), nullable=False)
    module = db.Column(db.String(60), nullable=False, index=True)
    description = db.Column(db.String(255))

    def __repr__(self) -> str:
        return f"<Permission {self.code}>"


class LoginSession(BaseModel):
    __tablename__ = "login_sessions"

    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), index=True)
    ip_address = db.Column(db.String(64))
    user_agent = db.Column(db.String(255))
    login_at = db.Column(db.DateTime, default=utcnow)
    logout_at = db.Column(db.DateTime)
    was_successful = db.Column(db.Boolean, default=True)
    failure_reason = db.Column(db.String(120))

    user = db.relationship("User", foreign_keys=[user_id])


class AuditLog(db.Model, TimestampMixin):
    __tablename__ = "audit_logs"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), index=True)
    action = db.Column(db.String(60), nullable=False, index=True)
    entity = db.Column(db.String(80), index=True)
    entity_id = db.Column(db.String(40))
    description = db.Column(db.Text)
    changes = db.Column(db.Text)  # JSON snapshot of before/after
    ip_address = db.Column(db.String(64))
    user_agent = db.Column(db.String(255))

    user = db.relationship("User", foreign_keys=[user_id])


class AccessLog(db.Model, TimestampMixin):
    __tablename__ = "access_logs"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), index=True)
    path = db.Column(db.String(255))
    method = db.Column(db.String(10))
    status_code = db.Column(db.Integer)
    ip_address = db.Column(db.String(64))
    duration_ms = db.Column(db.Integer)

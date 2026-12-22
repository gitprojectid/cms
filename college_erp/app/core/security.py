"""Security helpers: password policy, CSRF, file validation, tokens."""
import hmac
import secrets
from functools import wraps

from flask import abort, current_app, request, session

from app.core.rbac import current_user  # noqa: F401  (re-exported for convenience)


def validate_password_policy(password: str) -> list[str]:
    """Return a list of policy violations (empty when the password is valid)."""
    errors: list[str] = []
    min_len = current_app.config.get("PASSWORD_MIN_LENGTH", 8)
    if len(password) < min_len:
        errors.append(f"Password must be at least {min_len} characters long.")
    if not any(c.isupper() for c in password):
        errors.append("Password must contain an uppercase letter.")
    if not any(c.islower() for c in password):
        errors.append("Password must contain a lowercase letter.")
    if not any(c.isdigit() for c in password):
        errors.append("Password must contain a digit.")
    if not any(not c.isalnum() for c in password):
        errors.append("Password must contain a special character.")
    return errors


# ---------------------------------------------------------------------------
# CSRF protection (session based; no external dependency)
# ---------------------------------------------------------------------------
def generate_csrf_token() -> str:
    token = session.get("_csrf_token")
    if not token:
        token = secrets.token_urlsafe(32)
        session["_csrf_token"] = token
    return token


def validate_csrf() -> None:
    if not current_app.config.get("WTF_CSRF_ENABLED", True):
        return
    if request.method in {"GET", "HEAD", "OPTIONS", "TRACE"}:
        return
    sent = request.form.get("csrf_token") or request.headers.get("X-CSRF-Token")
    expected = session.get("_csrf_token")
    if not sent or not expected or not hmac.compare_digest(str(sent), str(expected)):
        abort(400, description="CSRF token missing or invalid.")


def csrf_protect(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        validate_csrf()
        return view(*args, **kwargs)

    return wrapper


# ---------------------------------------------------------------------------
# Uploads
# ---------------------------------------------------------------------------
def allowed_file(filename: str) -> bool:
    if "." not in filename:
        return False
    ext = filename.rsplit(".", 1)[1].lower()
    return ext in current_app.config.get("ALLOWED_UPLOAD_EXTENSIONS", set())


def secure_token(length: int = 32) -> str:
    return secrets.token_urlsafe(length)


def mask_secret(value: str | None) -> str:
    """Never expose secrets in the UI - show only a masked hint."""
    if not value:
        return ""
    if len(value) <= 4:
        return "****"
    return value[:2] + "*" * (len(value) - 4) + value[-2:]

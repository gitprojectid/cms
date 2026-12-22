"""Session-based authentication and role/permission based access control.

Authorization is enforced on the backend for every protected view; hiding a
button in the UI is never treated as security.
"""
from functools import wraps

from flask import abort, g, redirect, request, session, url_for

from app.extensions import db


def current_user():
    """Return the authenticated :class:`User` for the active request, or None."""
    return getattr(g, "user", None)


def load_current_user(user_cls):
    """Install a ``before_request`` hook that loads the session user."""

    def _loader():
        g.user = None
        uid = session.get("user_id")
        if uid:
            user = db.session.get(user_cls, uid)
            if user and user.is_active and not user.is_deleted:
                g.user = user
            else:
                session.clear()

    return _loader


def login_user(user, remember: bool = False):
    session.clear()
    session["user_id"] = user.id
    session["role_codes"] = sorted(user.role_codes)
    session.permanent = remember
    # fresh CSRF token for the new session
    session.pop("_csrf_token", None)


def logout_user():
    session.clear()


def login_required(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        if current_user() is None:
            return redirect(url_for("auth.login", next=request.full_path))
        return view(*args, **kwargs)

    return wrapper


def role_required(*codes: str):
    def decorator(view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            user = current_user()
            if user is None:
                return redirect(url_for("auth.login", next=request.full_path))
            if not user.has_role(*codes):
                abort(403, description="Your role is not permitted to access this resource.")
            return view(*args, **kwargs)

        return wrapper

    return decorator


def permission_required(*codes: str):
    """Require at least one of the supplied permission codes."""

    def decorator(view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            user = current_user()
            if user is None:
                return redirect(url_for("auth.login", next=request.full_path))
            if not any(user.has_permission(code) for code in codes):
                abort(403, description="You do not have permission to perform this action.")
            return view(*args, **kwargs)

        return wrapper

    return decorator

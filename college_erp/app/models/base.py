"""Reusable model mixins and the abstract base model.

Every table in the ERP inherits from :class:`BaseModel` so that it
automatically receives primary keys, timestamps, audit references,
status and soft-deletion support as required by the specification.
"""
from datetime import datetime

from app.extensions import db


def utcnow() -> datetime:
    return datetime.utcnow()


class TimestampMixin:
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=utcnow, onupdate=utcnow, nullable=False)


class SoftDeleteMixin:
    is_deleted = db.Column(db.Boolean, default=False, nullable=False, index=True)
    deleted_at = db.Column(db.DateTime, nullable=True)

    def soft_delete(self, commit: bool = True):
        self.is_deleted = True
        self.deleted_at = utcnow()
        if commit:
            db.session.commit()

    def restore(self, commit: bool = True):
        self.is_deleted = False
        self.deleted_at = None
        if commit:
            db.session.commit()


class BaseModel(db.Model, TimestampMixin, SoftDeleteMixin):
    """Abstract base for all domain tables."""

    __abstract__ = True

    id = db.Column(db.Integer, primary_key=True)
    created_by_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    status = db.Column(db.String(40), default="active", nullable=False, index=True)

    # -- helpers ---------------------------------------------------------
    def to_dict(self, exclude: set[str] | None = None) -> dict:
        exclude = exclude or set()
        data = {}
        for column in self.__table__.columns:
            if column.name in exclude:
                continue
            value = getattr(self, column.name)
            if isinstance(value, datetime):
                value = value.isoformat()
            data[column.name] = value
        return data

    @classmethod
    def active(cls):
        """Query helper that hides soft-deleted rows by default."""
        return cls.query.filter_by(is_deleted=False)

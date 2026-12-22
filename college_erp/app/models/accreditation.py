"""Accreditation, quality assurance and reporting records."""
from app.extensions import db
from app.models.base import BaseModel


class AccreditationBody(BaseModel):
    __tablename__ = "accreditation_bodies"

    name = db.Column(db.String(80), nullable=False)  # NAAC/NBA/NIRF/AICTE/UGC/ISO
    description = db.Column(db.String(255))


class AccreditationRecord(BaseModel):
    __tablename__ = "accreditation_records"

    body_id = db.Column(db.Integer, db.ForeignKey("accreditation_bodies.id"))
    criterion = db.Column(db.String(120))  # e.g. Criterion 1 - Curricular Aspects
    department_id = db.Column(db.Integer, db.ForeignKey("departments.id"))
    academic_year_id = db.Column(db.Integer, db.ForeignKey("academic_years.id"))
    title = db.Column(db.String(200))
    description = db.Column(db.Text)
    metric_value = db.Column(db.String(120))
    evidence_path = db.Column(db.String(255))
    status = db.Column(db.String(20), default="pending")  # pending/submitted/approved
    submitted_by_id = db.Column(db.Integer, db.ForeignKey("users.id"))
    approved_by_id = db.Column(db.Integer, db.ForeignKey("users.id"))
    version = db.Column(db.Integer, default=1)

    body = db.relationship("AccreditationBody")


class FeedbackRecord(BaseModel):
    __tablename__ = "feedback_records"

    feedback_type = db.Column(db.String(40))  # student/faculty/parent/alumni/employer
    subject_id = db.Column(db.Integer, db.ForeignKey("subjects.id"))
    employee_id = db.Column(db.Integer, db.ForeignKey("employees.id"))
    academic_year_id = db.Column(db.Integer, db.ForeignKey("academic_years.id"))
    rating = db.Column(db.Integer)  # 1..5
    comments = db.Column(db.Text)
    is_anonymous = db.Column(db.Boolean, default=True)
    submitted_by_id = db.Column(db.Integer, db.ForeignKey("users.id"))

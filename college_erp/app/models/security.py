"""Campus security and access control models."""
from app.extensions import db
from app.models.base import BaseModel


class AccessCard(BaseModel):
    __tablename__ = "access_cards"

    card_number = db.Column(db.String(40), unique=True)
    holder_type = db.Column(db.String(20))  # student/faculty/staff
    student_id = db.Column(db.Integer, db.ForeignKey("students.id"))
    employee_id = db.Column(db.Integer, db.ForeignKey("employees.id"))
    rfid_tag = db.Column(db.String(60))
    qr_token = db.Column(db.String(64))
    issued_on = db.Column(db.Date)
    valid_to = db.Column(db.Date)
    is_active = db.Column(db.Boolean, default=True)
    is_lost = db.Column(db.Boolean, default=False)

    student = db.relationship("Student")
    employee = db.relationship("Employee")


class Visitor(BaseModel):
    __tablename__ = "visitors"

    name = db.Column(db.String(150), nullable=False)
    phone = db.Column(db.String(30))
    id_proof_type = db.Column(db.String(40))
    id_proof_number = db.Column(db.String(60))
    purpose = db.Column(db.String(200))
    meeting_person = db.Column(db.String(150))
    host_department_id = db.Column(db.Integer, db.ForeignKey("departments.id"))
    pass_number = db.Column(db.String(30), unique=True)
    qr_token = db.Column(db.String(64))
    in_time = db.Column(db.DateTime)
    out_time = db.Column(db.DateTime)
    vehicle_number = db.Column(db.String(30))
    status = db.Column(db.String(20), default="in")  # in/out


class GateEntry(BaseModel):
    __tablename__ = "gate_entries"

    person_type = db.Column(db.String(20))  # student/faculty/staff/visitor/vehicle
    student_id = db.Column(db.Integer, db.ForeignKey("students.id"))
    employee_id = db.Column(db.Integer, db.ForeignKey("employees.id"))
    visitor_id = db.Column(db.Integer, db.ForeignKey("visitors.id"))
    gate = db.Column(db.String(40))
    direction = db.Column(db.String(10))  # in/out
    entry_time = db.Column(db.DateTime)
    method = db.Column(db.String(20), default="qr")  # qr/rfid/manual
    vehicle_number = db.Column(db.String(30))

    student = db.relationship("Student")
    visitor = db.relationship("Visitor")


class SecurityIncident(BaseModel):
    __tablename__ = "security_incidents"

    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    location = db.Column(db.String(150))
    incident_date = db.Column(db.DateTime)
    severity = db.Column(db.String(20), default="low")
    reported_by_id = db.Column(db.Integer, db.ForeignKey("users.id"))
    status = db.Column(db.String(20), default="open")  # open/investigating/resolved/closed
    action_taken = db.Column(db.Text)


class CCTVReference(BaseModel):
    """Metadata only - footage is never stored in the ERP database."""

    __tablename__ = "cctv_references"

    camera_name = db.Column(db.String(120))
    location = db.Column(db.String(150))
    building_id = db.Column(db.Integer, db.ForeignKey("buildings.id"))
    storage_reference = db.Column(db.String(255))
    retention_days = db.Column(db.Integer, default=30)
    status = db.Column(db.String(20), default="recording")

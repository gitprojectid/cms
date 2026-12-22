"""Hostel and accommodation models."""
from app.extensions import db
from app.models.base import BaseModel


class HostelBlock(BaseModel):
    __tablename__ = "hostel_blocks"

    name = db.Column(db.String(120), nullable=False)
    gender = db.Column(db.String(10))  # male/female
    building_id = db.Column(db.Integer, db.ForeignKey("buildings.id"))
    floors = db.Column(db.Integer, default=1)
    warden_id = db.Column(db.Integer, db.ForeignKey("employees.id"))
    capacity = db.Column(db.Integer, default=0)
    occupied = db.Column(db.Integer, default=0)

    warden = db.relationship("Employee")


class HostelRoom(BaseModel):
    __tablename__ = "hostel_rooms"

    block_id = db.Column(db.Integer, db.ForeignKey("hostel_blocks.id"))
    room_number = db.Column(db.String(20), nullable=False)
    floor = db.Column(db.Integer)
    capacity = db.Column(db.Integer, default=2)
    occupied_beds = db.Column(db.Integer, default=0)
    room_type = db.Column(db.String(30), default="shared")
    monthly_rent = db.Column(db.Numeric(10, 2), default=0)

    block = db.relationship("HostelBlock")


class HostelAllocation(BaseModel):
    __tablename__ = "hostel_allocations"

    student_id = db.Column(db.Integer, db.ForeignKey("students.id"))
    room_id = db.Column(db.Integer, db.ForeignKey("hostel_rooms.id"))
    bed_number = db.Column(db.String(10))
    check_in_date = db.Column(db.Date)
    check_out_date = db.Column(db.Date)
    status = db.Column(db.String(20), default="active")  # active/checked_out

    student = db.relationship("Student")
    room = db.relationship("HostelRoom")


class HostelLeave(BaseModel):
    __tablename__ = "hostel_leaves"

    student_id = db.Column(db.Integer, db.ForeignKey("students.id"))
    from_date = db.Column(db.Date)
    to_date = db.Column(db.Date)
    reason = db.Column(db.String(255))
    destination = db.Column(db.String(150))
    status = db.Column(db.String(20), default="pending")

    student = db.relationship("Student")


class MessRecord(BaseModel):
    __tablename__ = "mess_records"

    block_id = db.Column(db.Integer, db.ForeignKey("hostel_blocks.id"))
    record_date = db.Column(db.Date)
    meal = db.Column(db.String(20))  # breakfast/lunch/dinner
    menu = db.Column(db.Text)
    attendance_count = db.Column(db.Integer, default=0)
    cost = db.Column(db.Numeric(10, 2), default=0)


class HostelVisitor(BaseModel):
    __tablename__ = "hostel_visitors"

    student_id = db.Column(db.Integer, db.ForeignKey("students.id"))
    visitor_name = db.Column(db.String(150))
    relation = db.Column(db.String(60))
    phone = db.Column(db.String(30))
    purpose = db.Column(db.String(200))
    in_time = db.Column(db.DateTime)
    out_time = db.Column(db.DateTime)

    student = db.relationship("Student")

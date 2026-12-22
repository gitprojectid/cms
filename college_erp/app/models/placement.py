"""Placement and career development models."""
from app.extensions import db
from app.models.base import BaseModel


class Company(BaseModel):
    __tablename__ = "companies"

    name = db.Column(db.String(180), nullable=False)
    industry = db.Column(db.String(120))
    website = db.Column(db.String(150))
    contact_person = db.Column(db.String(150))
    contact_email = db.Column(db.String(150))
    contact_phone = db.Column(db.String(30))
    address = db.Column(db.String(255))
    tier = db.Column(db.String(20))
    is_active = db.Column(db.Boolean, default=True)


class PlacementDrive(BaseModel):
    __tablename__ = "placement_drives"

    company_id = db.Column(db.Integer, db.ForeignKey("companies.id"))
    title = db.Column(db.String(200))
    job_role = db.Column(db.String(150))
    job_description = db.Column(db.Text)
    package_lpa = db.Column(db.Numeric(6, 2), default=0)
    eligibility_cgpa = db.Column(db.Numeric(4, 2), default=0)
    eligible_departments = db.Column(db.String(255))
    drive_date = db.Column(db.Date)
    registration_deadline = db.Column(db.Date)
    location = db.Column(db.String(150))
    status = db.Column(db.String(20), default="upcoming")  # upcoming/ongoing/completed/cancelled

    company = db.relationship("Company")


class PlacementApplication(BaseModel):
    __tablename__ = "placement_applications"

    drive_id = db.Column(db.Integer, db.ForeignKey("placement_drives.id"))
    student_id = db.Column(db.Integer, db.ForeignKey("students.id"))
    resume_path = db.Column(db.String(255))
    applied_on = db.Column(db.Date)
    current_round = db.Column(db.String(60))
    status = db.Column(db.String(20), default="applied")  # applied/shortlisted/interview/selected/rejected/offered
    offer_package_lpa = db.Column(db.Numeric(6, 2), default=0)
    offer_letter_path = db.Column(db.String(255))

    drive = db.relationship("PlacementDrive")
    student = db.relationship("Student")


class StudentSkill(BaseModel):
    __tablename__ = "student_skills"

    student_id = db.Column(db.Integer, db.ForeignKey("students.id"))
    skill = db.Column(db.String(120))
    proficiency = db.Column(db.String(20))  # beginner/intermediate/advanced
    certified = db.Column(db.Boolean, default=False)

    student = db.relationship("Student")


class Internship(BaseModel):
    __tablename__ = "internships"

    student_id = db.Column(db.Integer, db.ForeignKey("students.id"))
    company_name = db.Column(db.String(180))
    role = db.Column(db.String(150))
    from_date = db.Column(db.Date)
    to_date = db.Column(db.Date)
    stipend = db.Column(db.Numeric(10, 2), default=0)
    status = db.Column(db.String(20), default="ongoing")  # ongoing/completed/certified
    certificate_path = db.Column(db.String(255))

    student = db.relationship("Student")

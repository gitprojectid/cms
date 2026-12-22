"""Human resource, payroll and recruitment models."""
from app.extensions import db
from app.models.base import BaseModel


class Payroll(BaseModel):
    __tablename__ = "payroll"

    employee_id = db.Column(db.Integer, db.ForeignKey("employees.id"), nullable=False)
    month = db.Column(db.Integer)
    year = db.Column(db.Integer)
    basic = db.Column(db.Numeric(12, 2), default=0)
    hra = db.Column(db.Numeric(12, 2), default=0)
    da = db.Column(db.Numeric(12, 2), default=0)
    allowances = db.Column(db.Numeric(12, 2), default=0)
    deductions = db.Column(db.Numeric(12, 2), default=0)
    pf = db.Column(db.Numeric(12, 2), default=0)
    esi = db.Column(db.Numeric(12, 2), default=0)
    professional_tax = db.Column(db.Numeric(12, 2), default=0)
    income_tax = db.Column(db.Numeric(12, 2), default=0)
    gross = db.Column(db.Numeric(12, 2), default=0)
    net_pay = db.Column(db.Numeric(12, 2), default=0)
    status = db.Column(db.String(20), default="draft")  # draft/approved/paid
    paid_on = db.Column(db.Date)

    employee = db.relationship("Employee")


class Payslip(BaseModel):
    __tablename__ = "payslips"

    payroll_id = db.Column(db.Integer, db.ForeignKey("payroll.id"))
    employee_id = db.Column(db.Integer, db.ForeignKey("employees.id"))
    payslip_number = db.Column(db.String(40), unique=True)
    file_path = db.Column(db.String(255))
    issued_on = db.Column(db.Date)

    employee = db.relationship("Employee")
    payroll = db.relationship("Payroll")


class Recruitment(BaseModel):
    __tablename__ = "recruitments"

    position = db.Column(db.String(150), nullable=False)
    department_id = db.Column(db.Integer, db.ForeignKey("departments.id"))
    vacancies = db.Column(db.Integer, default=1)
    qualification = db.Column(db.String(200))
    posted_on = db.Column(db.Date)
    closing_date = db.Column(db.Date)
    status = db.Column(db.String(20), default="open")  # open/closed/on_hold


class JobApplication(BaseModel):
    __tablename__ = "job_applications"

    recruitment_id = db.Column(db.Integer, db.ForeignKey("recruitments.id"))
    applicant_name = db.Column(db.String(180), nullable=False)
    email = db.Column(db.String(150))
    phone = db.Column(db.String(30))
    qualification = db.Column(db.String(200))
    experience_years = db.Column(db.Numeric(4, 1), default=0)
    resume_path = db.Column(db.String(255))
    interview_date = db.Column(db.DateTime)
    status = db.Column(db.String(20), default="applied")  # applied/shortlisted/interviewed/selected/rejected

    recruitment = db.relationship("Recruitment")


class TrainingRecord(BaseModel):
    __tablename__ = "training_records"

    employee_id = db.Column(db.Integer, db.ForeignKey("employees.id"))
    title = db.Column(db.String(180))
    provider = db.Column(db.String(150))
    from_date = db.Column(db.Date)
    to_date = db.Column(db.Date)
    status = db.Column(db.String(20), default="completed")
    certificate_path = db.Column(db.String(255))

    employee = db.relationship("Employee")

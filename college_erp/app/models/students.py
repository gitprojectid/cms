"""Student information system and admission models."""
from app.extensions import db
from app.models.base import BaseModel


class Student(BaseModel):
    __tablename__ = "students"

    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), unique=True)
    admission_number = db.Column(db.String(30), unique=True, nullable=False, index=True)
    registration_number = db.Column(db.String(30), unique=True, index=True)
    university_reg_number = db.Column(db.String(40))
    full_name = db.Column(db.String(180), nullable=False)
    date_of_birth = db.Column(db.Date)
    gender = db.Column(db.String(12))
    blood_group = db.Column(db.String(6))
    email = db.Column(db.String(180))
    phone = db.Column(db.String(30))
    photo_path = db.Column(db.String(255))
    department_id = db.Column(db.Integer, db.ForeignKey("departments.id"))
    course_id = db.Column(db.Integer, db.ForeignKey("courses.id"))
    batch_id = db.Column(db.Integer, db.ForeignKey("batches.id"))
    section_id = db.Column(db.Integer, db.ForeignKey("sections.id"))
    current_year = db.Column(db.Integer, default=1)
    current_semester = db.Column(db.Integer, default=1)
    roll_number = db.Column(db.String(20))
    admission_date = db.Column(db.Date)
    category = db.Column(db.String(20))  # GM/OBC/SC/ST/EWS
    quota = db.Column(db.String(30))  # Government/Management/NRI
    lifecycle_status = db.Column(db.String(20), default="active", index=True)
    scholarship_info = db.Column(db.Text)
    emergency_contact = db.Column(db.String(120))
    is_hosteller = db.Column(db.Boolean, default=False)
    uses_transport = db.Column(db.Boolean, default=False)
    graduation_date = db.Column(db.Date)

    user = db.relationship("User", back_populates="student", foreign_keys=[user_id])
    department = db.relationship("Department")
    course = db.relationship("Course")
    batch = db.relationship("Batch")
    section = db.relationship("Section")
    guardians = db.relationship("StudentGuardian", back_populates="student", cascade="all, delete-orphan")
    addresses = db.relationship("StudentAddress", back_populates="student", cascade="all, delete-orphan")
    documents = db.relationship("StudentDocument", back_populates="student", cascade="all, delete-orphan")
    enrollments = db.relationship("StudentEnrollment", back_populates="student", cascade="all, delete-orphan")
    status_history = db.relationship("StudentStatusHistory", back_populates="student", cascade="all, delete-orphan")

    @property
    def name(self) -> str:
        return self.full_name


class StudentGuardian(BaseModel):
    __tablename__ = "student_guardians"

    student_id = db.Column(db.Integer, db.ForeignKey("students.id"), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"))  # parent portal login
    name = db.Column(db.String(180), nullable=False)
    relation = db.Column(db.String(40))  # father/mother/guardian
    occupation = db.Column(db.String(120))
    phone = db.Column(db.String(30))
    email = db.Column(db.String(180))
    annual_income = db.Column(db.Numeric(12, 2))
    is_primary = db.Column(db.Boolean, default=False)

    student = db.relationship("Student", back_populates="guardians")
    user = db.relationship("User", foreign_keys=[user_id])


class StudentAddress(BaseModel):
    __tablename__ = "student_addresses"

    student_id = db.Column(db.Integer, db.ForeignKey("students.id"), nullable=False)
    address_type = db.Column(db.String(20), default="permanent")  # permanent/current
    line1 = db.Column(db.String(200))
    line2 = db.Column(db.String(200))
    city = db.Column(db.String(80))
    state = db.Column(db.String(80))
    pincode = db.Column(db.String(12))
    country = db.Column(db.String(80), default="India")

    student = db.relationship("Student", back_populates="addresses")


class StudentDocument(BaseModel):
    __tablename__ = "student_documents"

    student_id = db.Column(db.Integer, db.ForeignKey("students.id"), nullable=False)
    document_type = db.Column(db.String(60))  # TC/community/photo/signature/marksheet
    title = db.Column(db.String(150))
    file_path = db.Column(db.String(255))
    is_verified = db.Column(db.Boolean, default=False)
    verified_by_id = db.Column(db.Integer, db.ForeignKey("users.id"))

    student = db.relationship("Student", back_populates="documents")


class StudentAdmission(BaseModel):
    __tablename__ = "student_admissions"

    application_number = db.Column(db.String(30), unique=True, nullable=False, index=True)
    applicant_name = db.Column(db.String(180), nullable=False)
    date_of_birth = db.Column(db.Date)
    gender = db.Column(db.String(12))
    email = db.Column(db.String(180))
    phone = db.Column(db.String(30))
    parent_name = db.Column(db.String(180))
    parent_phone = db.Column(db.String(30))
    address = db.Column(db.Text)
    sslc_marks = db.Column(db.Numeric(6, 2))
    hsc_marks = db.Column(db.Numeric(6, 2))
    diploma_marks = db.Column(db.Numeric(6, 2))
    entrance_score = db.Column(db.Numeric(6, 2))
    applied_course_id = db.Column(db.Integer, db.ForeignKey("courses.id"))
    preferred_department_id = db.Column(db.Integer, db.ForeignKey("departments.id"))
    category = db.Column(db.String(20))
    quota = db.Column(db.String(30))
    merit_rank = db.Column(db.Integer)
    seat_allotted = db.Column(db.Boolean, default=False)
    status = db.Column(db.String(30), default="submitted", index=True)
    # submitted/under_review/merit_listed/counselled/allotted/confirmed/rejected/waitlisted/cancelled
    admission_number = db.Column(db.String(30))
    fee_paid = db.Column(db.Numeric(12, 2), default=0)
    remarks = db.Column(db.Text)
    confirmed_at = db.Column(db.DateTime)
    student_id = db.Column(db.Integer, db.ForeignKey("students.id"))

    applied_course = db.relationship("Course")
    preferred_department = db.relationship("Department")
    student = db.relationship("Student")

    # Documents uploaded during admission
    documents = db.relationship("AdmissionDocument", back_populates="admission", cascade="all, delete-orphan")


class AdmissionDocument(BaseModel):
    __tablename__ = "admission_documents"

    admission_id = db.Column(db.Integer, db.ForeignKey("student_admissions.id"), nullable=False)
    document_type = db.Column(db.String(60))
    file_path = db.Column(db.String(255))
    is_verified = db.Column(db.Boolean, default=False)

    admission = db.relationship("StudentAdmission", back_populates="documents")


class StudentEnrollment(BaseModel):
    __tablename__ = "student_enrollments"

    student_id = db.Column(db.Integer, db.ForeignKey("students.id"), nullable=False)
    academic_year_id = db.Column(db.Integer, db.ForeignKey("academic_years.id"))
    semester_number = db.Column(db.Integer)
    course_id = db.Column(db.Integer, db.ForeignKey("courses.id"))
    section_id = db.Column(db.Integer, db.ForeignKey("sections.id"))
    enrolled_on = db.Column(db.Date)
    is_current = db.Column(db.Boolean, default=True)

    student = db.relationship("Student", back_populates="enrollments")
    academic_year = db.relationship("AcademicYear")


class StudentStatusHistory(BaseModel):
    __tablename__ = "student_status_history"

    student_id = db.Column(db.Integer, db.ForeignKey("students.id"), nullable=False)
    from_status = db.Column(db.String(20))
    to_status = db.Column(db.String(20))
    reason = db.Column(db.String(255))
    changed_by_id = db.Column(db.Integer, db.ForeignKey("users.id"))

    student = db.relationship("Student", back_populates="status_history")


class StudentCertificate(BaseModel):
    __tablename__ = "student_certificates"

    student_id = db.Column(db.Integer, db.ForeignKey("students.id"), nullable=False)
    certificate_type = db.Column(db.String(60))  # bonafide/TC/conduct/course_completion
    certificate_number = db.Column(db.String(40), unique=True)
    purpose = db.Column(db.String(200))
    issued_date = db.Column(db.Date)
    issued_by_id = db.Column(db.Integer, db.ForeignKey("users.id"))
    file_path = db.Column(db.String(255))
    qr_token = db.Column(db.String(64))
    status = db.Column(db.String(20), default="requested")  # requested/approved/rejected/issued

    student = db.relationship("Student")

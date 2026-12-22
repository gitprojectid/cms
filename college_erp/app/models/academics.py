"""Academic operations: faculty/employees, attendance, timetable, assignments."""
from app.extensions import db
from app.models.base import BaseModel


class Employee(BaseModel):
    """Faculty and non-teaching staff share this table (distinguished by is_teaching)."""

    __tablename__ = "employees"

    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), unique=True)
    employee_id = db.Column(db.String(30), unique=True, nullable=False, index=True)
    full_name = db.Column(db.String(180), nullable=False)
    department_id = db.Column(db.Integer, db.ForeignKey("departments.id"))
    designation = db.Column(db.String(80))
    is_teaching = db.Column(db.Boolean, default=True)
    employment_type = db.Column(db.String(30), default="permanent")  # permanent/contract/guest
    qualification = db.Column(db.String(150))
    specialization = db.Column(db.String(180))
    experience_years = db.Column(db.Numeric(4, 1), default=0)
    joining_date = db.Column(db.Date)
    date_of_birth = db.Column(db.Date)
    gender = db.Column(db.String(12))
    email = db.Column(db.String(180))
    phone = db.Column(db.String(30))
    address = db.Column(db.Text)
    basic_salary = db.Column(db.Numeric(12, 2), default=0)
    bank_account = db.Column(db.String(40))
    bank_name = db.Column(db.String(120))
    ifsc_code = db.Column(db.String(20))
    pan_number = db.Column(db.String(20))
    pf_number = db.Column(db.String(30))
    max_weekly_hours = db.Column(db.Integer, default=18)
    photo_path = db.Column(db.String(255))

    user = db.relationship("User", back_populates="employee", foreign_keys=[user_id])
    department = db.relationship("Department", foreign_keys=[department_id])

    @property
    def name(self) -> str:
        return self.full_name


class CourseSubject(BaseModel):
    """Maps a subject to a course + semester in the curriculum."""

    __tablename__ = "course_subjects"

    course_id = db.Column(db.Integer, db.ForeignKey("courses.id"))
    subject_id = db.Column(db.Integer, db.ForeignKey("subjects.id"))
    semester_number = db.Column(db.Integer)

    course = db.relationship("Course")
    subject = db.relationship("Subject")


class FacultySubject(BaseModel):
    """Faculty allocation to a subject for a section in an academic year."""

    __tablename__ = "faculty_subjects"

    employee_id = db.Column(db.Integer, db.ForeignKey("employees.id"), nullable=False)
    subject_id = db.Column(db.Integer, db.ForeignKey("subjects.id"), nullable=False)
    section_id = db.Column(db.Integer, db.ForeignKey("sections.id"))
    academic_year_id = db.Column(db.Integer, db.ForeignKey("academic_years.id"))
    is_primary = db.Column(db.Boolean, default=True)

    employee = db.relationship("Employee")
    subject = db.relationship("Subject")
    section = db.relationship("Section")
    academic_year = db.relationship("AcademicYear")


class TimetablePeriod(BaseModel):
    __tablename__ = "timetable_periods"

    name = db.Column(db.String(30))  # Period 1
    start_time = db.Column(db.String(10))
    end_time = db.Column(db.String(10))
    order = db.Column(db.Integer, default=1)
    is_break = db.Column(db.Boolean, default=False)


class Timetable(BaseModel):
    __tablename__ = "timetables"

    section_id = db.Column(db.Integer, db.ForeignKey("sections.id"))
    subject_id = db.Column(db.Integer, db.ForeignKey("subjects.id"))
    employee_id = db.Column(db.Integer, db.ForeignKey("employees.id"))
    room_id = db.Column(db.Integer, db.ForeignKey("rooms.id"))
    period_id = db.Column(db.Integer, db.ForeignKey("timetable_periods.id"))
    academic_year_id = db.Column(db.Integer, db.ForeignKey("academic_years.id"))
    day_of_week = db.Column(db.Integer, default=1)  # 1=Mon .. 6=Sat
    is_lab = db.Column(db.Boolean, default=False)
    is_special = db.Column(db.Boolean, default=False)

    section = db.relationship("Section")
    subject = db.relationship("Subject")
    employee = db.relationship("Employee")
    room = db.relationship("Room")
    period = db.relationship("TimetablePeriod")


class Attendance(BaseModel):
    __tablename__ = "attendance"
    __table_args__ = (
        db.UniqueConstraint("student_id", "subject_id", "attendance_date", "period_id",
                            name="uq_attendance_student_subject_date_period"),
    )

    student_id = db.Column(db.Integer, db.ForeignKey("students.id"), nullable=False, index=True)
    subject_id = db.Column(db.Integer, db.ForeignKey("subjects.id"), index=True)
    section_id = db.Column(db.Integer, db.ForeignKey("sections.id"))
    employee_id = db.Column(db.Integer, db.ForeignKey("employees.id"))
    attendance_date = db.Column(db.Date, nullable=False, index=True)
    period_id = db.Column(db.Integer, db.ForeignKey("timetable_periods.id"))
    status = db.Column(db.String(20), default="present")  # present/absent/late/od/medical_leave
    method = db.Column(db.String(20), default="manual")  # manual/biometric/rfid/qr/import
    remarks = db.Column(db.String(255))

    student = db.relationship("Student")
    subject = db.relationship("Subject")
    section = db.relationship("Section")
    employee = db.relationship("Employee")
    period = db.relationship("TimetablePeriod")


class AttendanceCorrection(BaseModel):
    __tablename__ = "attendance_corrections"

    attendance_id = db.Column(db.Integer, db.ForeignKey("attendance.id"))
    requested_by_id = db.Column(db.Integer, db.ForeignKey("users.id"))
    old_status = db.Column(db.String(20))
    new_status = db.Column(db.String(20))
    reason = db.Column(db.String(255))
    status = db.Column(db.String(20), default="pending")  # pending/approved/rejected
    reviewed_by_id = db.Column(db.Integer, db.ForeignKey("users.id"))
    reviewed_at = db.Column(db.DateTime)

    attendance = db.relationship("Attendance")


class LeaveRequest(BaseModel):
    __tablename__ = "leave_requests"

    user_id = db.Column(db.Integer, db.ForeignKey("users.id"))
    employee_id = db.Column(db.Integer, db.ForeignKey("employees.id"))
    student_id = db.Column(db.Integer, db.ForeignKey("students.id"))
    leave_type = db.Column(db.String(30))  # casual/medical/od/duty_leave
    from_date = db.Column(db.Date)
    to_date = db.Column(db.Date)
    reason = db.Column(db.Text)
    status = db.Column(db.String(20), default="pending")
    approved_by_id = db.Column(db.Integer, db.ForeignKey("users.id"))
    approved_at = db.Column(db.DateTime)

    employee = db.relationship("Employee")
    student = db.relationship("Student")


class Assignment(BaseModel):
    __tablename__ = "assignments"

    subject_id = db.Column(db.Integer, db.ForeignKey("subjects.id"))
    section_id = db.Column(db.Integer, db.ForeignKey("sections.id"))
    employee_id = db.Column(db.Integer, db.ForeignKey("employees.id"))
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    max_marks = db.Column(db.Integer, default=10)
    due_date = db.Column(db.Date)
    attachment_path = db.Column(db.String(255))

    subject = db.relationship("Subject")
    section = db.relationship("Section")
    submissions = db.relationship("Submission", back_populates="assignment", cascade="all, delete-orphan")


class Submission(BaseModel):
    __tablename__ = "submissions"

    assignment_id = db.Column(db.Integer, db.ForeignKey("assignments.id"), nullable=False)
    student_id = db.Column(db.Integer, db.ForeignKey("students.id"), nullable=False)
    submitted_at = db.Column(db.DateTime)
    file_path = db.Column(db.String(255))
    marks = db.Column(db.Numeric(6, 2))
    feedback = db.Column(db.Text)
    status = db.Column(db.String(20), default="submitted")  # submitted/evaluated/late

    assignment = db.relationship("Assignment", back_populates="submissions")
    student = db.relationship("Student")

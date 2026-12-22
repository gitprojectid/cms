"""Institution structure, academics and curriculum models."""
from app.extensions import db
from app.models.base import BaseModel


class Institution(BaseModel):
    __tablename__ = "institutions"

    name = db.Column(db.String(200), nullable=False)
    code = db.Column(db.String(20), unique=True, nullable=False)
    address = db.Column(db.String(255))
    city = db.Column(db.String(80))
    state = db.Column(db.String(80))
    pincode = db.Column(db.String(12))
    phone = db.Column(db.String(30))
    email = db.Column(db.String(120))
    website = db.Column(db.String(150))
    logo_path = db.Column(db.String(255))
    email_domain = db.Column(db.String(120), default="college.edu")
    affiliation = db.Column(db.String(150))
    accreditation = db.Column(db.String(150))
    established_year = db.Column(db.Integer)

    campuses = db.relationship("Campus", back_populates="institution", cascade="all, delete-orphan")


class Campus(BaseModel):
    __tablename__ = "campuses"

    institution_id = db.Column(db.Integer, db.ForeignKey("institutions.id"), nullable=False)
    name = db.Column(db.String(150), nullable=False)
    code = db.Column(db.String(20))
    address = db.Column(db.String(255))
    city = db.Column(db.String(80))

    institution = db.relationship("Institution", back_populates="campuses")
    buildings = db.relationship("Building", back_populates="campus", cascade="all, delete-orphan")


class Building(BaseModel):
    __tablename__ = "buildings"

    campus_id = db.Column(db.Integer, db.ForeignKey("campuses.id"))
    name = db.Column(db.String(150), nullable=False)
    code = db.Column(db.String(20))
    building_type = db.Column(db.String(60))
    floors_count = db.Column(db.Integer, default=1)
    capacity = db.Column(db.Integer)
    construction_year = db.Column(db.Integer)
    maintenance_status = db.Column(db.String(40), default="good")

    campus = db.relationship("Campus", back_populates="buildings")
    floors = db.relationship("Floor", back_populates="building", cascade="all, delete-orphan")
    rooms = db.relationship("Room", back_populates="building")


class Floor(BaseModel):
    __tablename__ = "floors"

    building_id = db.Column(db.Integer, db.ForeignKey("buildings.id"), nullable=False)
    number = db.Column(db.Integer, nullable=False)
    name = db.Column(db.String(80))

    building = db.relationship("Building", back_populates="floors")


class Room(BaseModel):
    __tablename__ = "rooms"

    building_id = db.Column(db.Integer, db.ForeignKey("buildings.id"))
    floor_id = db.Column(db.Integer, db.ForeignKey("floors.id"))
    room_number = db.Column(db.String(20), nullable=False)
    room_type = db.Column(db.String(40), default="classroom")
    capacity = db.Column(db.Integer, default=0)
    has_projector = db.Column(db.Boolean, default=False)
    has_ac = db.Column(db.Boolean, default=False)
    network_points = db.Column(db.Integer, default=0)
    furniture_count = db.Column(db.Integer, default=0)
    is_available = db.Column(db.Boolean, default=True)

    building = db.relationship("Building", back_populates="rooms")
    floor = db.relationship("Floor")


class Department(BaseModel):
    __tablename__ = "departments"

    institution_id = db.Column(db.Integer, db.ForeignKey("institutions.id"))
    name = db.Column(db.String(150), nullable=False)
    code = db.Column(db.String(20), unique=True, nullable=False)
    hod_id = db.Column(db.Integer, db.ForeignKey("employees.id"))
    building_id = db.Column(db.Integer, db.ForeignKey("buildings.id"))
    email = db.Column(db.String(120))
    phone = db.Column(db.String(30))
    established_year = db.Column(db.Integer)

    hod = db.relationship("Employee", foreign_keys=[hod_id])
    courses = db.relationship("Course", back_populates="department")


class Program(BaseModel):
    __tablename__ = "programs"

    department_id = db.Column(db.Integer, db.ForeignKey("departments.id"))
    name = db.Column(db.String(150), nullable=False)
    code = db.Column(db.String(20))
    level = db.Column(db.String(40))  # UG / PG / Diploma / PhD

    department = db.relationship("Department")


class Course(BaseModel):
    __tablename__ = "courses"

    department_id = db.Column(db.Integer, db.ForeignKey("departments.id"))
    program_id = db.Column(db.Integer, db.ForeignKey("programs.id"))
    code = db.Column(db.String(20), unique=True, nullable=False)
    name = db.Column(db.String(180), nullable=False)
    degree_type = db.Column(db.String(40))  # B.E / B.Tech / M.E / MBA ...
    duration_years = db.Column(db.Integer, default=4)
    total_semesters = db.Column(db.Integer, default=8)
    total_credits = db.Column(db.Integer, default=0)
    intake = db.Column(db.Integer, default=60)
    regulation = db.Column(db.String(20))
    description = db.Column(db.Text)

    department = db.relationship("Department", back_populates="courses")
    program = db.relationship("Program")
    subjects = db.relationship("Subject", back_populates="course")


class AcademicYear(BaseModel):
    __tablename__ = "academic_years"

    name = db.Column(db.String(20), unique=True, nullable=False)  # 2025-2026
    start_date = db.Column(db.Date)
    end_date = db.Column(db.Date)
    is_current = db.Column(db.Boolean, default=False)


class Semester(BaseModel):
    __tablename__ = "semesters"

    academic_year_id = db.Column(db.Integer, db.ForeignKey("academic_years.id"))
    number = db.Column(db.Integer, nullable=False)  # 1..8
    name = db.Column(db.String(40))
    start_date = db.Column(db.Date)
    end_date = db.Column(db.Date)
    is_current = db.Column(db.Boolean, default=False)

    academic_year = db.relationship("AcademicYear")


class Batch(BaseModel):
    __tablename__ = "batches"

    course_id = db.Column(db.Integer, db.ForeignKey("courses.id"))
    name = db.Column(db.String(40), nullable=False)  # 2022-2026
    start_year = db.Column(db.Integer)
    end_year = db.Column(db.Integer)
    current_semester = db.Column(db.Integer, default=1)

    course = db.relationship("Course")


class Section(BaseModel):
    __tablename__ = "sections"

    batch_id = db.Column(db.Integer, db.ForeignKey("batches.id"))
    name = db.Column(db.String(10), nullable=False)  # A / B / C
    semester_number = db.Column(db.Integer)
    strength = db.Column(db.Integer, default=0)
    class_advisor_id = db.Column(db.Integer, db.ForeignKey("employees.id"))
    room_id = db.Column(db.Integer, db.ForeignKey("rooms.id"))

    batch = db.relationship("Batch")
    class_advisor = db.relationship("Employee", foreign_keys=[class_advisor_id])


class Subject(BaseModel):
    __tablename__ = "subjects"

    course_id = db.Column(db.Integer, db.ForeignKey("courses.id"))
    department_id = db.Column(db.Integer, db.ForeignKey("departments.id"))
    code = db.Column(db.String(20), nullable=False, index=True)
    name = db.Column(db.String(180), nullable=False)
    semester_number = db.Column(db.Integer)
    credits = db.Column(db.Integer, default=3)
    subject_type = db.Column(db.String(40), default="core")  # core/elective/lab/project
    theory_hours = db.Column(db.Integer, default=3)
    practical_hours = db.Column(db.Integer, default=0)
    internal_max = db.Column(db.Integer, default=40)
    external_max = db.Column(db.Integer, default=60)
    pass_mark = db.Column(db.Integer, default=40)
    prerequisite = db.Column(db.String(255))

    course = db.relationship("Course", back_populates="subjects")
    department = db.relationship("Department")


class Curriculum(BaseModel):
    __tablename__ = "curriculum"

    course_id = db.Column(db.Integer, db.ForeignKey("courses.id"))
    regulation = db.Column(db.String(20))
    version = db.Column(db.String(20), default="1.0")
    effective_from = db.Column(db.Date)
    description = db.Column(db.Text)

    course = db.relationship("Course")


class Syllabus(BaseModel):
    __tablename__ = "syllabus"

    subject_id = db.Column(db.Integer, db.ForeignKey("subjects.id"))
    unit_number = db.Column(db.Integer)
    title = db.Column(db.String(200))
    content = db.Column(db.Text)
    hours = db.Column(db.Integer, default=0)
    completion_percent = db.Column(db.Integer, default=0)

    subject = db.relationship("Subject")


class CourseOutcome(BaseModel):
    __tablename__ = "course_outcomes"

    subject_id = db.Column(db.Integer, db.ForeignKey("subjects.id"))
    code = db.Column(db.String(20))  # CO1
    description = db.Column(db.Text)

    subject = db.relationship("Subject")


class ProgramOutcome(BaseModel):
    __tablename__ = "program_outcomes"

    course_id = db.Column(db.Integer, db.ForeignKey("courses.id"))
    code = db.Column(db.String(20))  # PO1
    description = db.Column(db.Text)

    course = db.relationship("Course")


class COPOMapping(BaseModel):
    __tablename__ = "co_po_mappings"

    course_outcome_id = db.Column(db.Integer, db.ForeignKey("course_outcomes.id"))
    program_outcome_id = db.Column(db.Integer, db.ForeignKey("program_outcomes.id"))
    strength = db.Column(db.Integer, default=1)  # 1..3

    course_outcome = db.relationship("CourseOutcome")
    program_outcome = db.relationship("ProgramOutcome")

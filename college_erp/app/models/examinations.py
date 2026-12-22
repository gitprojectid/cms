"""Examination, question-paper, answer-sheet, marks and result models."""
from app.extensions import db
from app.models.base import BaseModel


class Examination(BaseModel):
    __tablename__ = "examinations"

    name = db.Column(db.String(150), nullable=False)
    exam_type = db.Column(db.String(40), default="semester")
    # unit_test/internal_1/internal_2/model/practical/semester/supplementary/arrear/improvement/viva/project/online
    academic_year_id = db.Column(db.Integer, db.ForeignKey("academic_years.id"))
    semester_number = db.Column(db.Integer)
    start_date = db.Column(db.Date)
    end_date = db.Column(db.Date)
    registration_deadline = db.Column(db.Date)
    exam_fee = db.Column(db.Numeric(10, 2), default=0)
    is_published = db.Column(db.Boolean, default=False)
    instructions = db.Column(db.Text)

    academic_year = db.relationship("AcademicYear")
    subjects = db.relationship("ExamSubject", back_populates="examination", cascade="all, delete-orphan")


class ExamSubject(BaseModel):
    __tablename__ = "exam_subjects"

    examination_id = db.Column(db.Integer, db.ForeignKey("examinations.id"), nullable=False)
    subject_id = db.Column(db.Integer, db.ForeignKey("subjects.id"), nullable=False)
    exam_date = db.Column(db.Date)
    session = db.Column(db.String(20))  # FN / AN
    start_time = db.Column(db.String(10))
    end_time = db.Column(db.String(10))
    max_marks = db.Column(db.Integer, default=100)
    pass_mark = db.Column(db.Integer, default=40)
    hall_id = db.Column(db.Integer, db.ForeignKey("exam_halls.id"))
    chief_invigilator_id = db.Column(db.Integer, db.ForeignKey("employees.id"))

    examination = db.relationship("Examination", back_populates="subjects")
    subject = db.relationship("Subject")
    hall = db.relationship("ExamHall")


class ExamCenter(BaseModel):
    __tablename__ = "exam_centers"

    name = db.Column(db.String(150), nullable=False)
    code = db.Column(db.String(20))
    address = db.Column(db.String(255))
    capacity = db.Column(db.Integer)


class ExamHall(BaseModel):
    __tablename__ = "exam_halls"

    center_id = db.Column(db.Integer, db.ForeignKey("exam_centers.id"))
    room_id = db.Column(db.Integer, db.ForeignKey("rooms.id"))
    name = db.Column(db.String(80))
    capacity = db.Column(db.Integer, default=0)
    rows = db.Column(db.Integer, default=1)
    columns = db.Column(db.Integer, default=1)

    center = db.relationship("ExamCenter")
    room = db.relationship("Room")


class ExamRegistration(BaseModel):
    __tablename__ = "exam_registrations"

    examination_id = db.Column(db.Integer, db.ForeignKey("examinations.id"), nullable=False)
    student_id = db.Column(db.Integer, db.ForeignKey("students.id"), nullable=False)
    registered_on = db.Column(db.Date)
    fee_paid = db.Column(db.Numeric(10, 2), default=0)
    is_eligible = db.Column(db.Boolean, default=False)
    eligibility_notes = db.Column(db.String(255))
    status = db.Column(db.String(20), default="registered")  # registered/eligible/rejected/absent

    examination = db.relationship("Examination")
    student = db.relationship("Student")


class SeatingAllocation(BaseModel):
    __tablename__ = "seating_allocations"

    exam_subject_id = db.Column(db.Integer, db.ForeignKey("exam_subjects.id"))
    student_id = db.Column(db.Integer, db.ForeignKey("students.id"))
    hall_id = db.Column(db.Integer, db.ForeignKey("exam_halls.id"))
    seat_number = db.Column(db.String(20))
    row_no = db.Column(db.Integer)
    column_no = db.Column(db.Integer)

    student = db.relationship("Student")
    hall = db.relationship("ExamHall")


class HallTicket(BaseModel):
    __tablename__ = "hall_tickets"

    student_id = db.Column(db.Integer, db.ForeignKey("students.id"), nullable=False)
    examination_id = db.Column(db.Integer, db.ForeignKey("examinations.id"), nullable=False)
    ticket_number = db.Column(db.String(40), unique=True)
    qr_token = db.Column(db.String(64))
    is_eligible = db.Column(db.Boolean, default=False)
    eligibility_notes = db.Column(db.String(255))
    issued_on = db.Column(db.Date)
    center_id = db.Column(db.Integer, db.ForeignKey("exam_centers.id"))
    hall_id = db.Column(db.Integer, db.ForeignKey("exam_halls.id"))
    seat_number = db.Column(db.String(20))

    student = db.relationship("Student")
    examination = db.relationship("Examination")
    center = db.relationship("ExamCenter")
    hall = db.relationship("ExamHall")


class QuestionBank(BaseModel):
    __tablename__ = "question_banks"

    subject_id = db.Column(db.Integer, db.ForeignKey("subjects.id"))
    unit_number = db.Column(db.Integer)
    question_text = db.Column(db.Text, nullable=False)
    question_type = db.Column(db.String(30), default="descriptive")  # mcq/short/descriptive
    difficulty = db.Column(db.String(20), default="medium")  # easy/medium/hard
    bloom_level = db.Column(db.String(30))  # remember/understand/apply/analyse/evaluate/create
    marks = db.Column(db.Integer, default=2)
    answer_text = db.Column(db.Text)
    created_by_id = db.Column(db.Integer, db.ForeignKey("users.id"))

    subject = db.relationship("Subject")


class QuestionPaper(BaseModel):
    __tablename__ = "question_papers"

    examination_id = db.Column(db.Integer, db.ForeignKey("examinations.id"))
    subject_id = db.Column(db.Integer, db.ForeignKey("subjects.id"))
    title = db.Column(db.String(180))
    version = db.Column(db.Integer, default=1)
    total_marks = db.Column(db.Integer, default=100)
    duration_minutes = db.Column(db.Integer, default=180)
    sections_json = db.Column(db.Text)  # section-wise structure + questions
    status = db.Column(db.String(20), default="draft")  # draft/moderated/approved/published
    is_confidential = db.Column(db.Boolean, default=True)
    approved_by_id = db.Column(db.Integer, db.ForeignKey("users.id"))
    approved_at = db.Column(db.DateTime)
    access_log = db.Column(db.Text)

    examination = db.relationship("Examination")
    subject = db.relationship("Subject")


class AnswerBooklet(BaseModel):
    __tablename__ = "answer_booklets"

    exam_subject_id = db.Column(db.Integer, db.ForeignKey("exam_subjects.id"))
    booklet_number = db.Column(db.String(40), unique=True)
    barcode = db.Column(db.String(60))
    qr_token = db.Column(db.String(64))
    student_id = db.Column(db.Integer, db.ForeignKey("students.id"))
    anonymous_code = db.Column(db.String(40))  # blind evaluation identifier
    status = db.Column(db.String(20), default="printed")
    # printed/distributed/collected/packed/dispatched/received/evaluated

    student = db.relationship("Student")
    exam_subject = db.relationship("ExamSubject")


class AnswerSheetBundle(BaseModel):
    __tablename__ = "answer_sheet_bundles"

    bundle_number = db.Column(db.String(40), unique=True)
    exam_subject_id = db.Column(db.Integer, db.ForeignKey("exam_subjects.id"))
    center_id = db.Column(db.Integer, db.ForeignKey("exam_centers.id"))
    booklet_count = db.Column(db.Integer, default=0)
    status = db.Column(db.String(20), default="created")
    # created/packed/sealed/dispatched/received
    dispatched_at = db.Column(db.DateTime)
    received_at = db.Column(db.DateTime)

    exam_subject = db.relationship("ExamSubject")


class ExaminerAllocation(BaseModel):
    __tablename__ = "examiner_allocations"

    exam_subject_id = db.Column(db.Integer, db.ForeignKey("exam_subjects.id"))
    examiner_id = db.Column(db.Integer, db.ForeignKey("employees.id"))
    role = db.Column(db.String(30), default="evaluator")  # evaluator/moderator/chief
    valuation_type = db.Column(db.String(20), default="single")  # single/double
    assigned_on = db.Column(db.Date)
    status = db.Column(db.String(20), default="assigned")

    examiner = db.relationship("Employee")
    exam_subject = db.relationship("ExamSubject")


class Mark(BaseModel):
    __tablename__ = "marks"
    __table_args__ = (
        db.UniqueConstraint("student_id", "subject_id", "examination_id", "assessment_type",
                            name="uq_mark_student_subject_exam_type"),
    )

    student_id = db.Column(db.Integer, db.ForeignKey("students.id"), nullable=False, index=True)
    subject_id = db.Column(db.Integer, db.ForeignKey("subjects.id"), nullable=False)
    examination_id = db.Column(db.Integer, db.ForeignKey("examinations.id"))
    assessment_type = db.Column(db.String(20), default="internal")  # internal/external/practical
    marks_obtained = db.Column(db.Numeric(6, 2), default=0)
    max_marks = db.Column(db.Integer, default=100)
    entered_by_id = db.Column(db.Integer, db.ForeignKey("users.id"))
    is_approved = db.Column(db.Boolean, default=False)
    approved_by_id = db.Column(db.Integer, db.ForeignKey("users.id"))

    student = db.relationship("Student")
    subject = db.relationship("Subject")
    examination = db.relationship("Examination")


class Result(BaseModel):
    __tablename__ = "results"
    __table_args__ = (
        db.UniqueConstraint("student_id", "subject_id", "examination_id", name="uq_result_student_subject_exam"),
    )

    student_id = db.Column(db.Integer, db.ForeignKey("students.id"), nullable=False, index=True)
    subject_id = db.Column(db.Integer, db.ForeignKey("subjects.id"), nullable=False)
    examination_id = db.Column(db.Integer, db.ForeignKey("examinations.id"))
    internal_marks = db.Column(db.Numeric(6, 2), default=0)
    external_marks = db.Column(db.Numeric(6, 2), default=0)
    practical_marks = db.Column(db.Numeric(6, 2), default=0)
    total_marks = db.Column(db.Numeric(6, 2), default=0)
    max_marks = db.Column(db.Integer, default=100)
    grade = db.Column(db.String(4))
    grade_point = db.Column(db.Numeric(4, 2), default=0)
    credits = db.Column(db.Integer, default=0)
    is_pass = db.Column(db.Boolean, default=False)
    is_published = db.Column(db.Boolean, default=False)

    student = db.relationship("Student")
    subject = db.relationship("Subject")
    examination = db.relationship("Examination")


class Transcript(BaseModel):
    __tablename__ = "transcripts"

    student_id = db.Column(db.Integer, db.ForeignKey("students.id"), nullable=False)
    transcript_number = db.Column(db.String(40), unique=True)
    cgpa = db.Column(db.Numeric(4, 2), default=0)
    total_credits = db.Column(db.Integer, default=0)
    issued_on = db.Column(db.Date)
    file_path = db.Column(db.String(255))
    qr_token = db.Column(db.String(64))
    status = db.Column(db.String(20), default="draft")

    student = db.relationship("Student")


class RevaluationRequest(BaseModel):
    __tablename__ = "revaluation_requests"

    student_id = db.Column(db.Integer, db.ForeignKey("students.id"), nullable=False)
    result_id = db.Column(db.Integer, db.ForeignKey("results.id"))
    request_type = db.Column(db.String(20), default="revaluation")  # revaluation/review
    reason = db.Column(db.Text)
    fee_paid = db.Column(db.Numeric(10, 2), default=0)
    status = db.Column(db.String(20), default="requested")
    revised_marks = db.Column(db.Numeric(6, 2))
    processed_by_id = db.Column(db.Integer, db.ForeignKey("users.id"))

    student = db.relationship("Student")
    result = db.relationship("Result")

"""Learning management system models."""
from app.extensions import db
from app.models.base import BaseModel


class CourseMaterial(BaseModel):
    __tablename__ = "course_materials"

    subject_id = db.Column(db.Integer, db.ForeignKey("subjects.id"))
    title = db.Column(db.String(200), nullable=False)
    material_type = db.Column(db.String(30), default="notes")  # notes/pdf/video/link/slide
    description = db.Column(db.Text)
    file_path = db.Column(db.String(255))
    external_url = db.Column(db.String(300))
    uploaded_by_id = db.Column(db.Integer, db.ForeignKey("employees.id"))
    unit_number = db.Column(db.Integer)
    is_published = db.Column(db.Boolean, default=True)

    subject = db.relationship("Subject")


class OnlineClass(BaseModel):
    __tablename__ = "online_classes"

    subject_id = db.Column(db.Integer, db.ForeignKey("subjects.id"))
    title = db.Column(db.String(200))
    scheduled_at = db.Column(db.DateTime)
    duration_minutes = db.Column(db.Integer, default=60)
    meeting_url = db.Column(db.String(300))
    recording_url = db.Column(db.String(300))
    employee_id = db.Column(db.Integer, db.ForeignKey("employees.id"))
    status = db.Column(db.String(20), default="scheduled")

    subject = db.relationship("Subject")


class Quiz(BaseModel):
    __tablename__ = "quizzes"

    subject_id = db.Column(db.Integer, db.ForeignKey("subjects.id"))
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    total_marks = db.Column(db.Integer, default=10)
    duration_minutes = db.Column(db.Integer, default=30)
    start_at = db.Column(db.DateTime)
    end_at = db.Column(db.DateTime)
    is_published = db.Column(db.Boolean, default=False)

    subject = db.relationship("Subject")
    questions = db.relationship("QuizQuestion", back_populates="quiz", cascade="all, delete-orphan")


class QuizQuestion(BaseModel):
    __tablename__ = "quiz_questions"

    quiz_id = db.Column(db.Integer, db.ForeignKey("quizzes.id"), nullable=False)
    question_text = db.Column(db.Text, nullable=False)
    option_a = db.Column(db.String(255))
    option_b = db.Column(db.String(255))
    option_c = db.Column(db.String(255))
    option_d = db.Column(db.String(255))
    correct_option = db.Column(db.String(2))
    marks = db.Column(db.Integer, default=1)

    quiz = db.relationship("Quiz", back_populates="questions")


class QuizAttempt(BaseModel):
    __tablename__ = "quiz_attempts"

    quiz_id = db.Column(db.Integer, db.ForeignKey("quizzes.id"))
    student_id = db.Column(db.Integer, db.ForeignKey("students.id"))
    started_at = db.Column(db.DateTime)
    submitted_at = db.Column(db.DateTime)
    score = db.Column(db.Numeric(6, 2), default=0)
    answers_json = db.Column(db.Text)

    quiz = db.relationship("Quiz")
    student = db.relationship("Student")


class ForumThread(BaseModel):
    __tablename__ = "forum_threads"

    subject_id = db.Column(db.Integer, db.ForeignKey("subjects.id"))
    title = db.Column(db.String(200), nullable=False)
    body = db.Column(db.Text)
    created_by_id = db.Column(db.Integer, db.ForeignKey("users.id"))
    is_resolved = db.Column(db.Boolean, default=False)

    subject = db.relationship("Subject")
    posts = db.relationship("ForumPost", back_populates="thread", cascade="all, delete-orphan")


class ForumPost(BaseModel):
    __tablename__ = "forum_posts"

    thread_id = db.Column(db.Integer, db.ForeignKey("forum_threads.id"), nullable=False)
    body = db.Column(db.Text)
    author_id = db.Column(db.Integer, db.ForeignKey("users.id"))

    thread = db.relationship("ForumThread", back_populates="posts")

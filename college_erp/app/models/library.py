"""Library automation models."""
from app.extensions import db
from app.models.base import BaseModel


class LibraryBook(BaseModel):
    __tablename__ = "library_books"

    isbn = db.Column(db.String(20))
    title = db.Column(db.String(255), nullable=False)
    author = db.Column(db.String(180))
    publisher = db.Column(db.String(150))
    edition = db.Column(db.String(40))
    subject_classification = db.Column(db.String(60))
    department_id = db.Column(db.Integer, db.ForeignKey("departments.id"))
    book_type = db.Column(db.String(30), default="book")  # book/journal/ebook/newspaper
    total_copies = db.Column(db.Integer, default=0)
    available_copies = db.Column(db.Integer, default=0)
    rack_number = db.Column(db.String(20))
    price = db.Column(db.Numeric(10, 2), default=0)

    copies = db.relationship("LibraryCopy", back_populates="book", cascade="all, delete-orphan")


class LibraryCopy(BaseModel):
    __tablename__ = "library_copies"

    book_id = db.Column(db.Integer, db.ForeignKey("library_books.id"), nullable=False)
    accession_number = db.Column(db.String(40), unique=True)
    barcode = db.Column(db.String(60))
    rfid_tag = db.Column(db.String(60))
    condition = db.Column(db.String(30), default="good")
    is_available = db.Column(db.Boolean, default=True)

    book = db.relationship("LibraryBook", back_populates="copies")


class LibraryTransaction(BaseModel):
    __tablename__ = "library_transactions"

    copy_id = db.Column(db.Integer, db.ForeignKey("library_copies.id"))
    book_id = db.Column(db.Integer, db.ForeignKey("library_books.id"))
    member_type = db.Column(db.String(20), default="student")  # student/faculty
    student_id = db.Column(db.Integer, db.ForeignKey("students.id"))
    employee_id = db.Column(db.Integer, db.ForeignKey("employees.id"))
    issue_date = db.Column(db.Date)
    due_date = db.Column(db.Date)
    return_date = db.Column(db.Date)
    renewal_count = db.Column(db.Integer, default=0)
    fine_amount = db.Column(db.Numeric(10, 2), default=0)
    fine_paid = db.Column(db.Boolean, default=False)
    status = db.Column(db.String(20), default="issued")  # issued/returned/overdue/lost

    book = db.relationship("LibraryBook")
    student = db.relationship("Student")


class LibraryMember(BaseModel):
    __tablename__ = "library_members"

    user_id = db.Column(db.Integer, db.ForeignKey("users.id"))
    member_code = db.Column(db.String(30), unique=True)
    member_type = db.Column(db.String(20))
    max_books = db.Column(db.Integer, default=3)
    is_active = db.Column(db.Boolean, default=True)

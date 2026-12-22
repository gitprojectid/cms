"""Fees, payments, accounting and financial models."""
from app.extensions import db
from app.models.base import BaseModel


class FeeStructure(BaseModel):
    __tablename__ = "fee_structures"

    name = db.Column(db.String(150), nullable=False)
    course_id = db.Column(db.Integer, db.ForeignKey("courses.id"))
    department_id = db.Column(db.Integer, db.ForeignKey("departments.id"))
    batch_id = db.Column(db.Integer, db.ForeignKey("batches.id"))
    academic_year_id = db.Column(db.Integer, db.ForeignKey("academic_years.id"))
    semester_number = db.Column(db.Integer)
    category = db.Column(db.String(20))  # GM/OBC/SC/ST
    total_amount = db.Column(db.Numeric(12, 2), default=0)
    installments = db.Column(db.Integer, default=1)

    course = db.relationship("Course")
    components = db.relationship("FeeComponent", back_populates="fee_structure", cascade="all, delete-orphan")


class FeeComponent(BaseModel):
    __tablename__ = "fee_components"

    fee_structure_id = db.Column(db.Integer, db.ForeignKey("fee_structures.id"), nullable=False)
    name = db.Column(db.String(120), nullable=False)
    category = db.Column(db.String(40))  # tuition/exam/lab/library/hostel/transport/misc
    amount = db.Column(db.Numeric(12, 2), default=0)
    is_refundable = db.Column(db.Boolean, default=False)
    due_date = db.Column(db.Date)

    fee_structure = db.relationship("FeeStructure", back_populates="components")


class StudentFeeAccount(BaseModel):
    __tablename__ = "student_fee_accounts"

    student_id = db.Column(db.Integer, db.ForeignKey("students.id"), nullable=False, unique=True)
    total_fee = db.Column(db.Numeric(12, 2), default=0)
    total_paid = db.Column(db.Numeric(12, 2), default=0)
    total_concession = db.Column(db.Numeric(12, 2), default=0)
    balance = db.Column(db.Numeric(12, 2), default=0)
    is_cleared = db.Column(db.Boolean, default=False)

    student = db.relationship("Student")


class Invoice(BaseModel):
    __tablename__ = "invoices"

    invoice_number = db.Column(db.String(40), unique=True, nullable=False)
    student_id = db.Column(db.Integer, db.ForeignKey("students.id"), nullable=False)
    academic_year_id = db.Column(db.Integer, db.ForeignKey("academic_years.id"))
    semester_number = db.Column(db.Integer)
    description = db.Column(db.String(200))
    amount = db.Column(db.Numeric(12, 2), default=0)
    paid_amount = db.Column(db.Numeric(12, 2), default=0)
    due_date = db.Column(db.Date)
    late_fee = db.Column(db.Numeric(12, 2), default=0)
    status = db.Column(db.String(20), default="unpaid")  # unpaid/partial/paid/overdue

    student = db.relationship("Student")
    payments = db.relationship("Payment", back_populates="invoice")


class Payment(BaseModel):
    __tablename__ = "payments"

    receipt_number = db.Column(db.String(40), unique=True, index=True)
    student_id = db.Column(db.Integer, db.ForeignKey("students.id"), nullable=False, index=True)
    invoice_id = db.Column(db.Integer, db.ForeignKey("invoices.id"))
    amount = db.Column(db.Numeric(12, 2), default=0)
    method = db.Column(db.String(30), default="cash")  # cash/upi/card/netbanking/transfer/gateway/dd
    transaction_ref = db.Column(db.String(80))
    paid_on = db.Column(db.DateTime)
    collected_by_id = db.Column(db.Integer, db.ForeignKey("users.id"))
    remarks = db.Column(db.String(255))
    status = db.Column(db.String(20), default="success")  # success/failed/cancelled

    student = db.relationship("Student")
    invoice = db.relationship("Invoice", back_populates="payments")
    transactions = db.relationship("PaymentTransaction", back_populates="payment", cascade="all, delete-orphan")


class PaymentTransaction(BaseModel):
    __tablename__ = "payment_transactions"

    payment_id = db.Column(db.Integer, db.ForeignKey("payments.id"), nullable=False)
    gateway = db.Column(db.String(40))
    gateway_reference = db.Column(db.String(120))
    request_payload = db.Column(db.Text)
    response_payload = db.Column(db.Text)
    status = db.Column(db.String(20), default="initiated")

    payment = db.relationship("Payment", back_populates="transactions")


class Receipt(BaseModel):
    __tablename__ = "receipts"

    receipt_number = db.Column(db.String(40), unique=True)
    payment_id = db.Column(db.Integer, db.ForeignKey("payments.id"))
    student_id = db.Column(db.Integer, db.ForeignKey("students.id"))
    amount = db.Column(db.Numeric(12, 2), default=0)
    issued_on = db.Column(db.DateTime)
    is_cancelled = db.Column(db.Boolean, default=False)
    cancelled_by_id = db.Column(db.Integer, db.ForeignKey("users.id"))
    cancel_reason = db.Column(db.String(255))

    student = db.relationship("Student")
    payment = db.relationship("Payment")


class Refund(BaseModel):
    __tablename__ = "refunds"

    student_id = db.Column(db.Integer, db.ForeignKey("students.id"))
    payment_id = db.Column(db.Integer, db.ForeignKey("payments.id"))
    amount = db.Column(db.Numeric(12, 2), default=0)
    reason = db.Column(db.String(255))
    status = db.Column(db.String(20), default="requested")  # requested/approved/processed/rejected
    approved_by_id = db.Column(db.Integer, db.ForeignKey("users.id"))
    processed_on = db.Column(db.DateTime)

    student = db.relationship("Student")


class Scholarship(BaseModel):
    __tablename__ = "scholarships"

    student_id = db.Column(db.Integer, db.ForeignKey("students.id"))
    name = db.Column(db.String(150))
    provider = db.Column(db.String(150))
    amount = db.Column(db.Numeric(12, 2), default=0)
    academic_year_id = db.Column(db.Integer, db.ForeignKey("academic_years.id"))
    status = db.Column(db.String(20), default="applied")  # applied/sanctioned/disbursed/rejected
    disbursed_on = db.Column(db.Date)

    student = db.relationship("Student")


class Concession(BaseModel):
    __tablename__ = "concessions"

    student_id = db.Column(db.Integer, db.ForeignKey("students.id"))
    concession_type = db.Column(db.String(60))  # fee_waiver/staff_ward/merit
    amount = db.Column(db.Numeric(12, 2), default=0)
    percent = db.Column(db.Numeric(5, 2), default=0)
    reason = db.Column(db.String(255))
    approved_by_id = db.Column(db.Integer, db.ForeignKey("users.id"))

    student = db.relationship("Student")


class Expense(BaseModel):
    __tablename__ = "expenses"

    category = db.Column(db.String(60))
    description = db.Column(db.String(200))
    amount = db.Column(db.Numeric(12, 2), default=0)
    vendor_id = db.Column(db.Integer, db.ForeignKey("vendors.id"))
    department_id = db.Column(db.Integer, db.ForeignKey("departments.id"))
    expense_date = db.Column(db.Date)
    approved_by_id = db.Column(db.Integer, db.ForeignKey("users.id"))
    voucher_number = db.Column(db.String(40))


class Budget(BaseModel):
    __tablename__ = "budgets"

    name = db.Column(db.String(150))
    department_id = db.Column(db.Integer, db.ForeignKey("departments.id"))
    financial_year = db.Column(db.String(20))
    allocated_amount = db.Column(db.Numeric(12, 2), default=0)
    spent_amount = db.Column(db.Numeric(12, 2), default=0)


class LedgerEntry(BaseModel):
    __tablename__ = "ledger_entries"

    entry_date = db.Column(db.Date)
    account = db.Column(db.String(80))  # cash/bank/fee_income/expense
    description = db.Column(db.String(200))
    debit = db.Column(db.Numeric(12, 2), default=0)
    credit = db.Column(db.Numeric(12, 2), default=0)
    reference = db.Column(db.String(80))
    financial_year = db.Column(db.String(20))

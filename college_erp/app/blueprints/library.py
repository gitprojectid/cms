"""Library automation: circulation dashboard, issue and return."""
from datetime import date, timedelta

from flask import Blueprint, flash, redirect, render_template, request, url_for
from sqlalchemy import func

from app.core.audit import log_action
from app.core.rbac import current_user, login_required, permission_required
from app.extensions import db
from app.models.library import (LibraryBook, LibraryCopy, LibraryTransaction)
from app.models.students import Student

bp = Blueprint("library_ops", __name__, url_prefix="/library")

LOAN_DAYS = 14
FINE_PER_DAY = 2


@bp.route("/dashboard")
@login_required
@permission_required("library.view")
def dashboard():
    total_books = LibraryBook.active().count()
    total_copies = LibraryCopy.active().count()
    issued = LibraryTransaction.query.filter_by(is_deleted=False, status="issued").count()
    overdue = LibraryTransaction.query.filter(
        LibraryTransaction.is_deleted.is_(False), LibraryTransaction.status == "issued",
        LibraryTransaction.due_date < date.today()).count()
    recent = LibraryTransaction.query.filter_by(is_deleted=False).order_by(
        LibraryTransaction.id.desc()).limit(10).all()
    return render_template("library/dashboard.html", total_books=total_books, total_copies=total_copies,
                           issued=issued, overdue=overdue, recent=recent)


@bp.route("/issue", methods=["POST"])
@login_required
@permission_required("library.create")
def issue():
    copy = db.session.get(LibraryCopy, int(request.form["copy_id"])) if request.form.get("copy_id") else None
    if not copy or not copy.is_available:
        flash("Copy not available for issue.", "danger")
        return redirect(url_for("library_ops.dashboard"))
    txn = LibraryTransaction(copy_id=copy.id, book_id=copy.book_id, member_type="student",
                             student_id=request.form.get("student_id") or None,
                             issue_date=date.today(), due_date=date.today() + timedelta(days=LOAN_DAYS),
                             status="issued")
    copy.is_available = False
    db.session.add(txn)
    book = db.session.get(LibraryBook, copy.book_id)
    if book and book.available_copies:
        book.available_copies -= 1
    log_action("issue", "LibraryTransaction", None, f"Issued copy {copy.accession_number}", commit=False)
    db.session.commit()
    flash("Book issued.", "success")
    return redirect(url_for("library_ops.dashboard"))


@bp.route("/return/<int:txn_id>", methods=["POST"])
@login_required
@permission_required("library.create")
def return_book(txn_id):
    txn = db.session.get(LibraryTransaction, txn_id)
    if not txn:
        flash("Transaction not found.", "danger")
        return redirect(url_for("library_ops.dashboard"))
    txn.return_date = date.today()
    txn.status = "returned"
    if txn.due_date and date.today() > txn.due_date:
        txn.fine_amount = (date.today() - txn.due_date).days * FINE_PER_DAY
    copy = db.session.get(LibraryCopy, txn.copy_id) if txn.copy_id else None
    if copy:
        copy.is_available = True
    book = db.session.get(LibraryBook, txn.book_id) if txn.book_id else None
    if book:
        book.available_copies = (book.available_copies or 0) + 1
    log_action("return", "LibraryTransaction", txn.id, "Book returned", commit=False)
    db.session.commit()
    flash(f"Book returned. Fine: {txn.fine_amount}", "success")
    return redirect(url_for("library_ops.dashboard"))
